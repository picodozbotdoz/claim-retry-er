# Build Guide — ESP32 iPhone Agent

A companion note to `REVIEW.md`. This answers a separate question: *if you wanted to build one of these yourself, what is actually involved?*

The short answer to "is the AI on the ESP32?" is **no**. The board is a $7 protocol adapter. The model runs in the cloud.

---

## 1. The control loop

```
                 ┌─────────────────────────┐
                 │         iPhone          │
                 │   real apps, no jailbreak│
                 │   AssistiveTouch pointer │
                 └───┬─────────────────▲───┘
        AirPlay      │                 │   HID mouse / keyboard
        Wi-Fi        │                 │   (USB or Bluetooth)
        H.264        ▼                 │
                 ┌─────────────────────────┐
                 │       ESP32-S3  ~$7     │
                 │  AirPlay sink           │
                 │  HID injector           │
                 │  (relays, never decodes)│
                 └───┬─────────────────▲───┘
        H.264 over   │                 │   BLE commands
        TCP :7201    ▼                 │   (tap x,y / swipe / key)
                 ┌─────────────────────────┐        ┌──────────────┐
                 │  Agent app (on the phone)│──────▶│  Cloud VLM   │
                 │  decode · plan · act     │◀──────│  returns x,y │
                 │  verify · log            │  HTTPS │              │
                 └─────────────────────────┘        └──────────────┘
```

The phone AirPlays to the board; the board hands the stream back to an app **on the same phone**; that app calls the cloud; the answer returns through the board as mouse movement. The phone is talking to itself through a translator.

**Why the loop exists at all.** iOS enforces two walls:

| Wall | Consequence | Workaround |
|---|---|---|
| An app cannot screenshot other apps | No system-wide "eyes" | AirPlay mirroring to an external sink |
| An app cannot inject touches into other apps | No "hands" | External Bluetooth/USB HID device |

The ESP32 sits exactly at those two boundaries. That is the entire reason a microcontroller appears in an AI stack.

---

## 2. What runs where

| Component | Hardware | Work |
|---|---|---|
| Eyes | iPhone → ESP32 | AirPlay receive, H.264 forward over TCP `:7201` |
| Brain | Cloud GPU (or laptop) | Look at frame + task, return `(x, y)` or an action |
| Hands | ESP32 | Emulate a mouse/keyboard; AssistiveTouch converts clicks to taps |
| Glue | Agent app on the phone | Decode, plan, calibrate, act, verify, log |

**The board cannot run the model.** Seeed XIAO ESP32-S3: dual-core Xtensa LX7 @ 240 MHz, 512 KB SRAM, 8 MB PSRAM, Wi-Fi + BLE 5, no NPU. A 4B model at bf16 is ~8 GB. It also cannot decode H.264 in real time — which is why it forwards the stream without decoding, and why a $7 chip is sufficient.

---

## 3. The gotcha that will bite you

iOS treats every external pointer as **relative movement**. A mouse can say "I moved 40 px right"; it can never say "go to (612, 884)".

So to tap an absolute coordinate the agent must:

1. **Home** — spam large negative deltas until the pointer clamps in a corner.
2. **Move** — apply exactly `(x, y)` as relative deltas.
3. **Click**, then **visually re-check** where the pointer actually landed.

Consequences: every tap costs extra HID events, drift accumulates, and small icons are harder in practice than in a benchmark. This is why the reference implementation "homes and visually recalibrates the relative pointer before fine taps."

The same asymmetry explains a review finding: a benchmark gives a clean image and a clean answer. The real loop has a pointer offset, 0.3–1 s of mirroring lag, and animations mid-flight. Expect **1.5–4 s per step**, not the 84 ms API figure.

---

## 4. Three build paths, easiest first

### Path 1 — Android, zero hardware (start here)

No board, no AirPlay, no HID. An app can capture its own screen via MediaProjection, and `adb shell input tap x y` injects touches over USB debugging. You get the complete perceive → decide → act loop in an afternoon and meet every failure mode cheaply.

### Path 2 — iPhone, fork the MIT repo

| Step | Detail |
|---|---|
| Board | **Seeed XIAO ESP32S3**, ~$7 — the *plain* one, not Sense or Plus (you need the 8 MB PSRAM) |
| Flash | Chrome or Edge over USB, ~30 s, no toolchain |
| App | TestFlight build; enable AssistiveTouch when prompted |
| Brain | Built-in line, or point it at any OpenAI-compatible vision endpoint |

The **repository is MIT** — fork it, modify it, ship it. Note this is the opposite of the model licence (`REVIEW.md` §3): the plumbing is free, the weights are not.

### Path 3 — from scratch

The hard 80% is not the AI. It is the **AirPlay receiver**: FairPlay handshake, pairing, H.264 depacketisation on a device with no decoder. Start from an existing open-source AirPlay stack rather than the crypto. The HID descriptor, BLE bridge and calibration loop are each roughly a weekend.

---

## 5. Bill of materials

| Item | Cost | Note |
|---|---|---|
| XIAO ESP32S3 | ~$7 | 8 MB PSRAM, plain variant |
| USB-C data cable | ~$3 | Data, not charge-only |
| iPhone | — | iOS 16.4+; USB-C plugs in directly, Lightning needs BT mode or a camera adapter |
| Vision model | $0–20/mo | API is fine to start; no GPU required |

---

## 6. Choosing the brain

**Do not build a product on `Manina-4B-HD-1.0`.** The repo is MIT; the weights are non-commercial, and §3.2 restricts using the outputs to train anything. Fine for learning, not for shipping.

Reasonable alternatives:

- **Qwen3-VL** — Apache-2.0, strong grounding, runs locally at 4B–8B.
- **UI-TARS** — purpose-built GUI agent family.
- **A hosted VLM API** — skip the GPU entirely for a first build.

Keep the **two-model split** the reference project uses: a cheap planner ("tap the share button") plus a small grounder ("that's at 0.89, 0.06"). It halves cost and lets you swap the grounder independently.

---

## 7. What will actually break

- **Keyboard input** — text fields need a different HID report path than taps.
- **Scroll inertia** — momentum keeps moving after the gesture ends.
- **Animations** — a tap mid-transition lands on the wrong element.
- **Permission dialogs and 2FA** — system UI, often unscriptable.
- **Ads and interstitials** — unpredictable overlays.

Build a **verify step** — screenshot after every action and compare — or the agent will tap into a void for twenty steps. And check the target app's terms of service before automating it.
