"""Manina-4B-HD-1.0: Single-pass GUI grounding on Qwen/Qwen3.5-4B."""
from dataclasses import asdict, dataclass
import json, math, os, types
from typing import Dict, Tuple, Union
from PIL import Image
import torch
import torch.nn as nn
import torch.nn.functional as F
from safetensors.torch import load_file
from transformers import AutoImageProcessor, AutoTokenizer, Qwen3_5ForConditionalGeneration
from transformers.utils import cached_file

DECODE_MODES = {"bm_kl": "support_kl", "bm_kl_iou": "support_kl_iou", "stock": "argmax"}


@dataclass
class LocateResult:
    point: Tuple[float, float]
    box: Tuple[float, float, float, float]
    present_prob: float
    iou_prob: float
    confidence: float
    def to_dict(self) -> dict: return asdict(self)


def _resize_budget(width: int, height: int, max_tokens: int, max_upscale: float = 2.0, patch: int = 32) -> Tuple[int, int]:
    scale = min(math.sqrt(max_tokens * patch * patch / (width * height)), max_upscale)
    while True:
        w, h = max(patch, int(round(width * scale / patch)) * patch), max(patch, int(round(height * scale / patch)) * patch)
        if (w // patch) * (h // patch) <= max_tokens: return w, h
        scale *= 0.98


def _fourier_2d(xy: torch.Tensor, bands: int = 16) -> torch.Tensor:
    ang = xy.unsqueeze(-1) * ((2.0 ** torch.arange(bands, device=xy.device, dtype=xy.dtype)) * math.pi)
    return torch.cat([ang.sin(), ang.cos()], dim=-1).flatten(-2)


class ManinaLocatorHead(nn.Module):
    def __init__(self, hidden: int = 2560, dim: int = 512, bins: int = 64, lo: float = -0.1, hi: float = 1.0, bands: int = 16):
        super().__init__()
        self.bands, self.num_bins, in_box = bands, bins, 2 * hidden + 4 * bands
        self.query_norm, self.visual_norm = nn.LayerNorm(hidden), nn.LayerNorm(hidden)
        self.presence = nn.Sequential(nn.Linear(hidden, dim), nn.GELU(), nn.Linear(dim, 1))
        self.center_q, self.center_k = nn.Linear(hidden, dim), nn.Linear(hidden, dim)
        self.edge = nn.Sequential(nn.Linear(in_box, 2 * dim), nn.GELU(), nn.Linear(2 * dim, 4 * bins))
        self.iou = nn.Sequential(nn.Linear(in_box, dim), nn.GELU(), nn.Linear(dim, 1))
        self.register_buffer("bin_centers", torch.linspace(lo, hi, bins), persistent=False)

    def decode(self, h_q: torch.Tensor, h_vis: torch.Tensor, gh: int, gw: int, mode: str = "support_kl",
               topk: int = 16, iou_weight: float = 0.25) -> dict:
        mode = DECODE_MODES.get(mode, mode)
        q, v = self.query_norm(h_q.float()), self.visual_norm(h_vis.float())
        logits = (self.center_q(q) @ self.center_k(v).T) / math.sqrt(self.center_q.out_features)
        prob = logits.softmax(dim=-1)
        yy, xx = torch.meshgrid(torch.arange(gh, device=v.device), torch.arange(gw, device=v.device), indexing="ij")
        centers = torch.stack([(xx.flatten() + 0.5) / gw, (yy.flatten() + 0.5) / gh], dim=-1).float()
        k, M = min(topk, centers.shape[0]), q.shape[0]
        _, idx = logits.topk(k, dim=-1)
        v_k, c_k = v[idx], centers[idx]
        feat = torch.cat([q.unsqueeze(1).expand(M, k, -1), v_k, _fourier_2d(c_k, self.bands)], dim=-1).reshape(M * k, -1)
        off = (self.edge(feat).view(M, k, 4, self.num_bins).softmax(dim=-1) * self.bin_centers).sum(dim=-1)
        cbox = torch.stack([c_k[..., 0] - off[..., 0], c_k[..., 1] - off[..., 1],
                            c_k[..., 0] + off[..., 2], c_k[..., 1] + off[..., 3]], dim=-1).clamp(0.0, 1.0)
        ciou, pres = torch.sigmoid(self.iou(feat).view(M, k)), torch.sigmoid(self.presence(q).squeeze(-1))
        hx, hy, px, py = 0.5 / gw, 0.5 / gh, centers[:, 0].view(1, 1, -1), centers[:, 1].view(1, 1, -1)
        ov = (torch.minimum(px + hx, cbox[..., 2:3]) - torch.maximum(px - hx, cbox[..., 0:1])).clamp(min=0.0) * (
            torch.minimum(py + hy, cbox[..., 3:4]) - torch.maximum(py - hy, cbox[..., 1:2])).clamp(min=0.0)
        q_dist = ov / ov.sum(dim=-1, keepdim=True).clamp(min=1e-12)
        kl = (q_dist * (q_dist.clamp(min=1e-9).log() - prob.clamp(min=1e-9).log().unsqueeze(1))).sum(dim=-1).masked_fill(ov.sum(dim=-1) <= 1e-11, 1e9)
        sels = {"argmax": torch.zeros(M, dtype=torch.long, device=v.device), "support_kl": kl.argmin(dim=-1),
                "support_kl_iou": (kl - iou_weight * ciou.clamp(min=1e-6).log()).argmin(dim=-1)}
        ar, pick = torch.arange(M, device=v.device), lambda s: {"box": cbox[torch.arange(M, device=v.device), s], "iou": ciou[torch.arange(M, device=v.device), s], "present": pres}
        return {m: pick(s) for m, s in sels.items()} if mode == "all" else pick(sels[mode])


class ManinaHDLocator(nn.Module):
    def __init__(self, backbone: Qwen3_5ForConditionalGeneration, head: ManinaLocatorHead, processor, cfg: dict,
                 device: torch.device, dtype: torch.dtype):
        super().__init__()
        self.backbone, self.manina_locator, self.processor, self.cfg, self.device, self.dtype = backbone, head, processor, cfg, device, dtype
        tok = processor.tokenizer
        tid, enc = tok.convert_tokens_to_ids, lambda s: tok(s, add_special_tokens=False)["input_ids"]
        self._enc, self._img_id = enc, tid("<|image_pad|>")
        self._p_head, self._p_tail = [tid("<|im_start|>"), *enc("user\n"), tid("<|vision_start|>")], [tid("<|vision_end|>")]
        self._q_head = [*enc("\n"), tid("<|object_ref_start|>")]
        self._q_tail = [tid("<|object_ref_end|>"), tid("<|im_end|>"), *enc("\n"), tid("<|im_start|>"), *enc("assistant\n"), tid("<|box_start|>")]

    @classmethod
    def from_pretrained(cls, model_name_or_path: str = "manina-ai/Manina-4B-HD-1.0", device: str = None,
                        dtype: torch.dtype = None, token: str = None, device_map: str = None) -> "ManinaHDLocator":
        token = token or os.environ.get("HF_TOKEN")
        dev = torch.device(device or ("cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")))
        dtype = dtype or (torch.bfloat16 if dev.type == "cuda" else torch.float32)
        cfg = json.load(open(cached_file(model_name_or_path, "config.json", token=token), encoding="utf-8")).get("manina_locator", {})
        backbone = Qwen3_5ForConditionalGeneration.from_pretrained(
            model_name_or_path, dtype=dtype, attn_implementation="sdpa", token=token, device_map=device_map).eval()
        for m in backbone.modules():
            if isinstance(m, nn.Conv3d) and tuple(m.kernel_size) == tuple(m.stride) and m.padding == (0, 0, 0):
                m.forward = lambda x, _m=m: F.linear(x.flatten(1).to(_m.weight.dtype), _m.weight.flatten(1), _m.bias).view(x.shape[0], -1, 1, 1, 1)
        if device_map is None: backbone.to(dev)
        head = ManinaLocatorHead(backbone.config.text_config.hidden_size, cfg.get("head_dim", 512), cfg.get("edge_bins", 64),
                                 cfg.get("edge_lo", -0.1), cfg.get("edge_hi", 1.0), cfg.get("fourier_bands", 16))
        head.load_state_dict({k.removeprefix("manina_locator."): v for k, v in load_file(cached_file(model_name_or_path, "locator.safetensors", token=token)).items()})
        try: ip = AutoImageProcessor.from_pretrained(model_name_or_path, token=token)
        except ImportError: ip = AutoImageProcessor.from_pretrained(model_name_or_path, token=token, use_fast=False)
        proc = types.SimpleNamespace(tokenizer=AutoTokenizer.from_pretrained(model_name_or_path, token=token), image_processor=ip)
        return cls(backbone, head.to(dev).float().eval(), proc, cfg, dev, dtype)

    @torch.no_grad()
    def locate(self, image: Union[str, os.PathLike, Image.Image], instruction: str, max_visual_tokens: int = 1280,
               decode: str = None) -> Union[LocateResult, Dict[str, LocateResult]]:
        im = (Image.open(image) if not isinstance(image, Image.Image) else image).convert("RGB")
        w, h = _resize_budget(*im.size, max_visual_tokens or self.cfg.get("max_visual_tokens", 1280), self.cfg.get("max_upscale", 2.0))
        pv = self.processor.image_processor(images=[im.resize((w, h), Image.BICUBIC)], do_resize=False, return_tensors="pt")
        gh, gw = int(pv["image_grid_thw"][0, 1] // 2), int(pv["image_grid_thw"][0, 2] // 2)
        n_vis, grid = gh * gw, pv["image_grid_thw"].to(self.device)
        img_out = self.backbone.model.get_image_features(pv["pixel_values"].to(self.device, dtype=self.dtype), grid, return_dict=True)
        p_ids, q_ids = self._p_head + [self._img_id] * n_vis + self._p_tail, self._q_head + self._enc(instruction)[: self.cfg.get("max_query_tokens", 96)] + self._q_tail
        Lp, Lq = len(p_ids), len(q_ids)
        p_t, q_t = torch.tensor([p_ids], dtype=torch.long, device=self.device), torch.tensor([q_ids], dtype=torch.long, device=self.device)
        mm_p = torch.zeros((1, Lp), dtype=torch.int32, device=self.device)
        mm_p[0, len(self._p_head): len(self._p_head) + n_vis] = 1
        pos_p, rope_d = self.backbone.model.get_rope_index(p_t, mm_token_type_ids=mm_p, image_grid_thw=grid)
        pos_q = (torch.arange(Lp, Lp + Lq, device=self.device) + rope_d[0, 0]).view(1, 1, -1).expand(3, 1, -1)
        mask_q = torch.zeros((1, 1, Lq, Lp + Lq), dtype=self.dtype, device=self.device)
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=(self.device.type == "cuda" and self.dtype == torch.bfloat16)):
            op = self.backbone.model(input_ids=p_t, mm_encoder_outputs={"image": img_out}, image_grid_thw=grid, position_ids=pos_p, use_cache=True)
            oq = self.backbone.model.language_model(input_ids=q_t, position_ids=pos_q, past_key_values=op.past_key_values,
                                                    attention_mask={"full_attention": mask_q, "linear_attention": None}, use_cache=False)
        raw = self.manina_locator.decode(oq.last_hidden_state[0, -1:], op.last_hidden_state[0, len(self._p_head): len(self._p_head) + n_vis],
                                         gh, gw, decode or self.cfg.get("default_decode", "support_kl"),
                                         self.cfg.get("topk_candidates", 16), self.cfg.get("iou_weight", 0.25))
        pack = lambda d: (lambda bx, pp, ip: LocateResult(((bx[0] + bx[2]) / 2.0, (bx[1] + bx[3]) / 2.0), bx, pp, ip, round(pp * ip, 6)))(
            tuple(float(v) for v in d["box"][0].tolist()), round(float(d["present"][0].item()), 6), round(float(d["iou"][0].item()), 6))
        return {m: pack(v) for m, v in raw.items()} if isinstance(raw, dict) and "box" not in raw else pack(raw)

    __call__ = locate


ManinaHD = ManinaHDLocator
