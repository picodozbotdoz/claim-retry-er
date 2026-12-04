---
license: other
license_name: manina-research-1.0
license_link: LICENSE
base_model:
  - Qwen/Qwen3.5-4B
library_name: transformers
pipeline_tag: image-text-to-text
tags:
  - gui-grounding
  - mobile-agent
  - computer-use
  - screenspot-v2
  - qwen3.5
  - vision-language
  - arxiv:2612.00985
---

# Manina-4B-HD-1.0

**Single-Pass Mobile, Desktop & Web GUI Grounding at a 1,280-Token Visual Budget**

[![arXiv](https://img.shields.io/badge/arXiv-2612.00985-b31b1b)](https://arxiv.org/abs/2612.00985)
[![Papers with Code: #3 on iOSWorld (Vision-only)](https://paperswithcode.co/api/v1/papers/2612.00985/leaderboard-badge.svg?eval=51962&live=1)](https://paperswithcode.co/api/v1/papers/2612.00985/leaderboard-badge-link?eval=51962)
[![ScreenSpot-v2 mobile](https://img.shields.io/badge/ScreenSpot--v2%20mobile-96.81%25-16837a)](https://paperswithcode.co/api/v1/papers/2612.00985/leaderboard-badge-link?eval=51835)
[![Interactive Demo](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Interactive%20Demo-black)](https://huggingface.co/spaces/henryht11111/Manina-4B-HD-1.0-Demo)
[![Run on Real Phone](https://img.shields.io/badge/GitHub-ESP32%20%2F%20Mobile%20Agent-181717?logo=github)](https://github.com/onehumanbeing/esp32-iphone-agent?utm_source=huggingface&utm_medium=model_card&utm_campaign=manina_hd_1_0)
[![Commercial Lite API](https://img.shields.io/badge/API-Manina%20Lite%20(640%20tok)-0A0A0A)](https://manina.ai/llm?utm_source=huggingface&utm_medium=model_card&utm_campaign=manina_hd_1_0)

**Manina-4B-HD-1.0** is a 4-billion-parameter visual grounding model built on `Qwen/Qwen3.5-4B` for localizing UI elements from raw screenshots in a **single forward pass**. Instead of generating coordinate digits token-by-token, a lightweight spatial readout head (`manina_locator`) predicts target presence, normalized bounding box `[x1, y1, x2, y2]`, click point `(x, y)`, and localization quality directly over at most **1,280 visual tokens** (`32x32` px per merged visual token, zero multi-turn zoom-in cropping).

- **ScreenSpot-v2 mobile (501)**: **96.81% (`485 / 501`)** — **93.36%** on unlabeled mobile icons (`197 / 211`) and **99.31%** on mobile text (`288 / 290`), outperforming larger 8B GUI models (`UI-Venus-1.5-8B`: `484 / 501`, `96.6%`) while cutting the matched-budget `Qwen/Qwen3.5-4B` mobile icon error rate by **36.4%**. On `ScreenSpot-v2 mobile`, only two 72B models on the public leaderboard score higher.
- **ScreenSpot-v2 Overall (1,272)**: **94.18% (`1,198 / 1,272`)** (`support_kl` — Desktop `317 / 334`, Web `396 / 437`, Mobile `485 / 501`) / **94.34% (`1,200 / 1,272`)** (`support_kl_iou`).
- **93%+ Bilingual & Dense Super-App Mastery**: Sustains **93%+ single-pass grounding** across both English (`92.6%+`) and dense Simplified Chinese (`93.9%+`) real-phone interfaces, with **~300 ms** live browser verification on our [Interactive ZeroGPU Space](https://huggingface.co/spaces/henryht11111/Manina-4B-HD-1.0-Demo).

---

## Quickstart (~5 Lines)

Download [`manina_hd.py`](./manina_hd.py) (~139 lines, zero custom dependencies beyond `torch`, `transformers`, `safetensors`, `Pillow`):

```python
from manina_hd import ManinaHDLocator

locator = ManinaHDLocator.from_pretrained("manina-ai/Manina-4B-HD-1.0")
pred = locator.locate("screenshot.png", "share button in the top bar")
print(pred.point, pred.box, pred.confidence)
# (0.8974, 0.0557) (0.8651, 0.0382, 0.9297, 0.0732) 0.9412
```

---

## ScreenSpot-v2 Evaluation (Single-Pass, Deterministic, Zero Zoom-In)

All `Manina-4B-HD-1.0` and `Qwen/Qwen3.5-4B` evaluations are single-model, greedy, 1-pass runs with zero iterative cropping or test-time ensembles:

| Model | Params | Max Vis Tokens | Mobile Text (290) | Mobile Icon (211) | **Mobile Total (501)** | Desktop (334) | Web (437) | **All (1,272)** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GUI-Owl-1.5-4B | 4B | — | — | — | 94.3% | — | — | — |
| UI-Venus-1.5-2B | 2B | — | — | — | 95.4% | — | — | — |
| UI-Venus-1.5-8B | 8B | — | — | — | 96.6% | — | — | — |
| `Qwen/Qwen3.5-4B` (`computer_use`, matched) | 4B | 1,280 | **99.31%** | 89.57% | 95.21% (`477`) | 93.41% | 90.39% | 93.08% (`1,184`) |
| `Qwen/Qwen3.5-4B` (`computer_use`, 3.1x budget) | 4B | 4,000 | **99.31%** | 88.15% | 94.61% (`474`) | 94.01% | **91.53%** | 93.40% (`1,188`) |
| **Manina-4B-HD-1.0** (`support_kl`) | 4B | 1,280 | **99.31%** | **93.36%** | **96.81% (`485`)** | 94.91% (`317`) | 90.62% (`396`) | 94.18% (`1,198`) |
| **Manina-4B-HD-1.0** (`support_kl_iou`) | 4B | 1,280 | **99.31%** | 92.89% | 96.61% (`484`) | **95.21% (`318`)** | 91.08% (`398`) | **94.34% (`1,200`)** |

Full item-by-item reproducible predictions (`screenspot_v2_predictions.jsonl`) and `.eval_results/screenspot_v2.yaml` are included in this repository.

---

## Evaluation Integrity

- Built on `Qwen/Qwen3.5-4B` with strictly zero end-user screenshots, logs, or interaction traces.
- Strict benchmark isolation: zero overlap with `ScreenSpot-v2` evaluation images, evaluated deterministically in a single forward pass with zero test-time ensembles or zoom-in retries.

---

## Prompting Tip & Hosted Commercial `Lite-1.0` (`Locate & Act`)

- **Pass one concrete visible UI target per call:** Describe the exact visible icon, button, or row you want tapped (e.g. `"the search icon in the top right"` or `"右上角搜索图标"`), while letting your planner decompose multi-step goals.
- **Skip the `$0.01+` / `2–4s` per-step planner in production:** Open-weight `HD-1.0` only outputs static boxes. For live phone products, **`Manina-4B-Lite-1.0`** gives your agent both **Eyes (`Locate`) and Hands (`Act`)** at **`84 ms` (`/v1/locate`) · `113 ms` (`/v1/act`) server P50**—faster than human visual reaction time (`~250 ms`)—at **`$0.0003` per call** (`≈ $0.002` per full task):

| Capability | **Manina-4B-HD-1.0** (This Repo) | **Manina-4B-Lite-1.0** ([manina.ai/docs](https://manina.ai/docs?utm_source=huggingface&utm_medium=model_card_table&utm_campaign=manina_hd_1_0)) |
|---|---|---|
| Visual Token Budget | 1,280 tokens (high-detail static localization) | 640 tokens (purpose-built for 540 px live mobile streams) |
| Typical Server Latency | `~300 ms` warm on Hugging Face ZeroGPU (`~650 ms` stock `transformers`) | **`84 ms` P50** (`/v1/locate`) · **`113 ms` P50** (`/v1/act`) on dedicated A100 CUDA-Graph stack |
| Output Capabilities | **Eyes only (`Locate`):** `[x1, y1, x2, y2]` + `(x, y)` grounding | **Eyes *and* Hands (`Locate & Act`):** full closed-loop mobile actions (`TAP`, `SWIPE`, `TYPE`, `KEY`, `BACK`, `HOME`, `OPEN`, `WAIT`, `DONE`), step tracking, and calibrated `op_prob` handback |
| Primary Use Case | Offline benchmarking, UI verification, research | Live iPhone & Android autonomous control ([esp32-iphone-agent](https://github.com/onehumanbeing/esp32-iphone-agent?utm_source=huggingface&utm_medium=model_card_table&utm_campaign=manina_hd_1_0) · `npm i -g esp32agent` · `OpenCode for Phone-Use` CLI coming soon) |

---

## License & Citation

Released under the [Manina Research License 1.0](./LICENSE) (built on `Qwen/Qwen3.5-4B`).

Technical report: [arXiv:2612.00985](https://arxiv.org/abs/2612.00985).

```bibtex
@misc{yuan2026manina4bhd,
  title         = {Manina-4B-HD-1.0: Single-Pass Mobile GUI Grounding at a 1,280-Token Visual Budget},
  author        = {Henry Yuan},
  year          = {2026},
  eprint        = {2612.00985},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CV},
  url           = {https://arxiv.org/abs/2612.00985}
}
```
