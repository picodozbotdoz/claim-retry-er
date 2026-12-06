# RE Plan: RTL8822BU (rtw88_8822bu) Firmware vs Windows Behaviour

**Goal:** reverse-engineer the Linux `rtw88_8822bu` driver + its firmware, and compare
behaviour with the Windows driver, to find the root cause of a suspected firmware issue.

---

## 1. Key technical finding: the firmware is MIPS32 LE

I downloaded the actual firmware blob used by the driver from
[`lwfinger/rtw88`](https://github.com/lwfinger/rtw88) (`firmware/rtw8822b_fw.bin`,
161,240 bytes) and parsed its header against `struct rtw_fw_hdr` in `fw.h`:

| Field | Value |
|---|---|
| Signature | `0x8822` |
| Version | 30.20.0 |
| Build date | 2020-05-14 14:21 |
| H2C format version | 14 |
| DMEM | addr `0x80200000`, size `0x2bc8` (11,208 bytes) |
| IMEM | addr `0x80000000`, size `0x249c0` (149,952 bytes) |
| EMEM | size 0 |

The addresses `0x80000000` (IMEM/kseg0) and `0x80200000` (DMEM) are classic MIPS.
Decisive confirmation comes from `fw.c` in the driver, which dumps firmware crash
state through these registers:

```
REG_ARFR2_V1 -> "EPC"       (Exception PC)
REG_ARFRH2_V1 -> "BADADDR"  (Bad virtual address)
REG_ARFR3_V1 -> "CAUSE"     (MIPS Cause register)
REG_ARFRH3_V1 -> "Status"   (MIPS Status register)
REG_ARFR4   -> "SP"
REG_ARFRH4  -> "RA"
```

`EPC`, `BadVAddr`, `Cause`, `Status` are **MIPS coprocessor-0 exception registers**.
The RTL8822B's embedded firmware core is MIPS32 little-endian.

### What this means for emu-rpc

`emu-rpc` **does have a native MIPS32-LE backend** (`Emu(arch="mips", mode="32le")`,
`Library/mips.py` using `UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN`). I verified that
Unicorn executes instructions from the firmware's IMEM region correctly — the CPU
and endianness match. So **emu-rpc can serve as the emulation harness** for this work.

**Important caveat:** the on-disk IMEM is high-entropy (~6.9 bits/byte) and contains
no conventional `addiu $sp, $sp, -N` function prologues, and standalone execution
immediately faults on unmapped memory. The blob is not plain, position-independent
code — it is a mapped image that expects the chip's register/MMIO space and internal
RAM layout to exist. Do **not** expect to `emulate()` the whole firmware and have it
"boot". The realistic use is targeted emulation of individual firmware routines
after you have located them (see §3).

---

## 2. Understand the driver + firmware interface first

The Linux side is clean and well documented in source. Key files in `lwfinger/rtw88`:

| File | What it gives you |
|---|---|
| `fw.h:316` | `struct rtw_fw_hdr` — the 64-byte firmware header parsed above |
| `fw.h:553-581` | `H2C_CMD_*` command IDs (`0x00` RSVD_PAGE, `0x20` PWR_MODE, `0x40` RA_INFO, `0x56/57` BCN_FILTER, `0x59` SCAN, `0x5A` ADAPTIVITY, `0x6d` WIFI_CALIBRATION, `0x80` WOWLAN, …) |
| `fw.h:8-15` | H2C packet register interface: `REG_HMETFR`, `REG_HMEBOX0..3` + `_EX` |
| `fw.c:30-63` | C2H interface: `REG_CPWM`, `REG_FWISR/IMR`; crash-dump registers above |
| `mac.c:694-746` | `start_download_firmware()` — DMEM → IMEM → EMEM download order, checksum validation |
| `usb.c:175` | `rtw_usb_write_firmware_page()` — 196-byte control-transfer chunks over USB EP0 |
| `main.c:1882` | reads `h2c_fmt_ver` from the header into `fw->h2c_version` |
| `rtw8822b.c:2528` | `.fw_name = "rtw88/rtw8822b_fw.bin"` — note: **one firmware for all 8822B variants** (BE/BU/BS) |

The firmware is downloaded via USB vendor control transfers (`usb_control_msg`,
`RTW_USB_CMD_WRITE`) in 196-byte blocks, then the WLAN CPU is released. Any
"firmware problem" on USB is as likely to be a **download/transfer problem** or an
**H2C format mismatch** as it is to be a bug in the firmware code itself.

---

## 3. Recommended workflow

### Phase A — Capture the wire traffic (do this first; highest signal)

You cannot compare Linux and Windows behaviour without traces. This is more valuable
than emulation at the start.

1. **Linux:** enable `usbmon` (`modprobe usbmon`) and capture with Wireshark, filter
   `usb.transfer_type == URB_CONTROL && usb.endpoint_address == 0x80/0x00`.
   Look for the firmware download sequence (repeated 196-byte OUT control writes to
   the device) and the subsequent H2C mailbox writes to `REG_HMEBOX0..3`.
2. **Windows:** install USBPcap + Wireshark, run the vendor driver through a full
   init/associate cycle, capture the same endpoint.
3. Diff the two sequences: firmware blob bytes, download chunking, and the ordered
   list of `(register, value)` H2C writes. A mismatch in **H2C command IDs/order**
   points to driver behaviour; a mismatch in **firmware bytes** points to the blob.

Enable the driver's own firmware debug on Linux
(`CONFIG_RTW_DEBUG`, `rtw_dbg_is_enabled(RTW_DBG_FW)`) — `fw_dump_dbg_info()` prints
the H2C/C2H registers and MIPS core registers on failure.

### Phase B — Obtain and compare both firmware images

- Linux: `firmware/rtw8822b_fw.bin` (above).
- Windows: extract the `.bin`/embedded array from the vendor driver package
  (Realtek typically ships `rtw8822b_fw.bin` or `rtl8822bu_fw.bin` under
  `%SystemRoot%\System32\DRIVERS\` or embedded in the `.sys`).
- Parse both headers with the script in §4 and compare version, date, H2C format
  version, sizes, and a byte-level diff of IMEM/DMEM. A different `h2c_fmt_ver`
  between the two drivers is a strong root-cause candidate.

### Phase C — Emulate targeted routines with emu-rpc (where this repo helps)

Once you have located a routine of interest (e.g. a checksum validator, an H2C
dispatcher, or an IQK routine referenced from strings like
`config_phydm_parameter_init_8822b`):

1. Map IMEM at the address the driver uses (driver masks off bit 31 of
   `imem_addr`, so `0x80000000` → physical `0x00000000`) and DMEM at `0x00200000`.
2. Use `emu-rpc`'s `mem_map`, `mem_write`, `setReg` (PC/SP), and `step`/`emulate`
   commands to run the routine in isolation.
3. Use `break-n-jump`, `hook-sequence`, and `record-calls` to intercept accesses to
   emulated MMIO registers and observe what the firmware reads/writes.
4. Use `setTrace` / `writeTrace` to log executed PCs and reconstruct control flow.

The starter script below does steps 1–2 and sets up the harness.

### Phase D — Compare against the vendor-derived Linux driver

The in-kernel `rtw88` driver was rewritten from scratch and is **not** a port of the
Windows driver. For a like-for-like comparison, also read the out-of-tree
vendor-derived driver [`morrownr/88x2bu-20210702`](https://github.com/morrownr/88x2bu-20210702)
— its code structure and H2C handling are much closer to the Windows `.sys` driver
and will make Windows↔Linux differences far easier to interpret.

---

## 4. Starter script

See `/workspace/rtw8822b_fw_probe.py`. It parses the firmware header, maps IMEM/DMEM
in an emu-rpc MIPS32-LE instance, and prints register state after stepping. Run:

```bash
pip install -e /path/to/emu-rpc
python3 /workspace/rtw8822b_fw_probe.py /path/to/rtw8822b_fw.bin
```

---

## 5. Honest assessment of emu-rpc's role

| Task | emu-rpc useful? | Better tool |
|---|---|---|
| Capture Linux/Windows USB traffic | No | usbmon + USBPcap + Wireshark |
| Parse/compare firmware headers & bytes | No (script instead) | Python + `fw.h` |
| Emulate whole firmware to "boot" it | **No** — needs chip MMIO model | Hardware/QEMU-style chip model |
| Emulate isolated firmware routines | **Yes** — MIPS32 LE matches | — |
| Hook/trace H2C handling in emulated code | **Yes** — `hook-sequence`, `record-calls` | — |
| Understand Linux driver logic | Partly | Source reading + `fw.h`/`mac.c` |

**Bottom line:** emu-rpc is a useful *second-stage* tool for this investigation —
its MIPS32-LE backend genuinely matches the RTL8822B firmware, and its hook/trace
commands are well suited to studying isolated routines. But the first and most
decisive step is USB traffic capture and firmware-image comparison; start there,
then use emulation to drill into whatever differs.
