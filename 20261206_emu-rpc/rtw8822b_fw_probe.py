#!/usr/bin/env python3
"""Probe a Realtek RTL8822B firmware image with emu-rpc (MIPS32 LE).

Parses the 64-byte rtw_fw_hdr, maps DMEM/IMEM into a Unicorn MIPS32-LE engine via
the emu-rpc Emu facade, and lets you step/emulate from a chosen offset.

Usage:
    python3 rtw8822b_fw_probe.py FIRMWARE.bin [--entry 0xOFFSET] [--steps N]

The driver (lwfinger/rtw88, mac.c:start_download_firmware) downloads DMEM first,
then IMEM, then EMEM, masking off bit 31 of each header address. On-disk layout:
    [0x00..0x40)  header
    [0x40..0x40+dmem_size)       DMEM image
    [next imem_size bytes)       IMEM image  -> vaddr 0x80000000 (physical 0x0)
    [next emem_size bytes)       EMEM image (usually empty)
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

# emu-rpc lives at the repo you cloned; adjust PYTHONPATH or install with pip -e.
try:
    from emulator import Emu
    from Library.architecture import TraceOptions
except ImportError as exc:  # pragma: no cover
    sys.exit(
        "emu-rpc not importable. Run 'pip install -e /path/to/emu-rpc' "
        f"or set PYTHONPATH. ({exc})"
    )


def parse_header(data: bytes) -> dict:
    sig, cat, func, ver, subv, subi, rsvd, feature = struct.unpack_from(
        "<HBBHBBII", data, 0
    )
    month, day, hour, minute, year, _ = struct.unpack_from("<BBBBHH", data, 0x10)
    mem_usage = data[0x18]
    h2c_fmt = struct.unpack_from("<H", data, 0x1C)[0]
    dmem_addr, dmem_size, _, _, imem_size, emem_size, emem_addr, imem_addr = (
        struct.unpack_from("<8I", data, 0x20)
    )
    return {
        "signature": sig,
        "version": f"{ver}.{subv}.{subi}",
        "build": f"{year}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}",
        "h2c_fmt_ver": h2c_fmt,
        "feature": feature,
        "dmem_addr": dmem_addr,
        "dmem_size": dmem_size,
        "imem_addr": imem_addr,
        "imem_size": imem_size,
        "emem_addr": emem_addr,
        "emem_size": emem_size if mem_usage & (1 << 4) else 0,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("firmware", type=Path)
    ap.add_argument("--entry", type=lambda x: int(x, 0), default=0xCE00,
                    help="IMEM-relative entry offset (default: 0xce00)")
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--trace", action="store_true")
    args = ap.parse_args()

    data = args.firmware.read_bytes()
    hdr = parse_header(data)
    print("== RTL8822B firmware header ==")
    for k, v in hdr.items():
        print(f"  {k:12s}: {v if not isinstance(v, int) else hex(v)}")

    if hdr["signature"] != 0x8822:
        print("! signature is not 0x8822 — is this an RTL8822B image?", file=sys.stderr)

    dmem_off = 0x40
    imem_off = dmem_off + hdr["dmem_size"]
    dmem = data[dmem_off:dmem_off + hdr["dmem_size"]]
    imem = data[imem_off:imem_off + hdr["imem_size"]]

    # The driver masks bit 31: 0x80000000 -> 0x00000000, 0x80200000 -> 0x00200000.
    imem_phys = hdr["imem_addr"] & ~0x80000000
    dmem_phys = hdr["dmem_addr"] & ~0x80000000
    print(f"\nIMEM: file 0x{imem_off:x} -> phys 0x{imem_phys:x} ({len(imem)} bytes)")
    print(f"DMEM: file 0x{dmem_off:x} -> phys 0x{dmem_phys:x} ({len(dmem)} bytes)")

    emu = Emu(arch="mips", mode="32le", stack=0x100000, stacklen=0x10000)
    emu.silentStart()
    engine = emu.emu.engine

    # Map IMEM (0x0, size 0x249c0) and DMEM (0x200000, size 0x2bc8) separately.
    # Write via Unicorn directly to avoid the facade's verbose data logging.
    engine.mem_map(imem_phys, 0x30000)
    engine.mem_write(imem_phys, bytes(imem))
    engine.mem_map(dmem_phys, 0x4000)
    engine.mem_write(dmem_phys, bytes(dmem))
    engine.mem_map(0x100000, 0x10000)  # stack

    if args.trace:
        emu.setTrace(
            TraceOptions.TRACE_CODE | TraceOptions.TRACE_PC
        )

    from unicorn.mips_const import UC_MIPS_REG_PC, UC_MIPS_REG_29

    entry = imem_phys + args.entry
    engine.reg_write(UC_MIPS_REG_PC, entry)
    engine.reg_write(UC_MIPS_REG_29, 0x108000)  # SP

    print(f"\nStepping {args.steps} instructions from 0x{entry:x} ...")
    try:
        engine.emu_start(entry, entry + 0x100, count=args.steps)
    except Exception as exc:  # Unicorn UcError or similar
        print(f"Emulation stopped: {type(exc).__name__}: {exc}")
        print("  (expected if the routine touches unmapped chip MMIO)")
    print(f"PC = 0x{engine.reg_read(UC_MIPS_REG_PC):x}")
    print(f"SP = 0x{engine.reg_read(UC_MIPS_REG_29):x}")
    if args.trace:
        emu.showTrace()


if __name__ == "__main__":
    main()
