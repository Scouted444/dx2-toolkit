#!/usr/bin/env python3
"""Cross-compile a DX2 app (sdk/src/crt0.s + your C files) into a raw ARM
program bank ready to hand to kpa-creator's `replace-bank` / project.py.

Needs clang with an ARM backend and LLVM's lld/objcopy (both ship with
clang on Debian/Ubuntu/most Linux; on Windows use WSL or a standalone
LLVM install - see docs/BUILDING.md).

    python tools/build_app.py apps/probe -o build/probe.bin
    python tools/build_app.py apps/probe --load-address 0x500000 --memory 0x2000

Default load address (0x7C0000) matches every real DX2 .KPA program bank
kpa-creator has examined; override it if your own firmware's reference app
uses a different one (check with: kpa-creator info your_app.KPA).
"""
import argparse
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SDK = ROOT / "sdk"
TARGET = "armv5te-none-eabi"
DEFAULT_LOAD = 0x7C0000
DEFAULT_MEMORY = 0x8000


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode:
        sys.stderr.write(f"$ {' '.join(cmd)}\n{result.stdout}{result.stderr}")
        raise SystemExit(1)
    return result.stdout


def find_sources(app_dir: Path) -> list[Path]:
    return sorted(p for p in app_dir.glob("*.c"))


def build(app_dir: Path, output: Path, load_address: int, memory_size: int,
          extra_includes: list[Path], defines: list[str]):
    work = output.parent / (output.stem + "_obj")
    work.mkdir(parents=True, exist_ok=True)
    objects = []

    crt0_o = work / "crt0.o"
    run(["clang", f"--target={TARGET}", "-march=armv5te", "-c", str(SDK / "src" / "crt0.s"), "-o", str(crt0_o)])
    objects.append(crt0_o)

    includes = ["-I", str(SDK / "include")] + [x for d in extra_includes for x in ("-I", str(d))]
    define_flags = [f"-DDX2_LOAD_ADDRESS={load_address}"] + [f"-D{d}" for d in defines]
    for src in find_sources(app_dir):
        obj = work / (src.stem + ".o")
        run(["clang", f"--target={TARGET}", "-march=armv5te", "-ffreestanding", "-fno-builtin",
             "-fno-stack-protector", "-Os", "-Wall", "-Wextra", *includes, *define_flags,
             "-c", str(src), "-o", str(obj)])
        objects.append(obj)

    elf = work / "app.elf"
    run(["clang", f"--target={TARGET}", "-fuse-ld=lld", "-nostdlib", "-static",
         f"-Wl,-T,{SDK / 'linker.ld'}",
         f"-Wl,--defsym=LOAD_ADDRESS={load_address}",
         f"-Wl,--defsym=MEMORY_SIZE={memory_size}",
         *[str(o) for o in objects], "-o", str(elf)])

    raw = work / "app.bin"
    run(["llvm-objcopy", "-O", "binary", str(elf), str(raw)])

    data = bytearray(raw.read_bytes())
    if len(data) < 16:
        raise SystemExit("Linked output is smaller than the 16-byte header - build failed")
    struct.pack_into("<I", data, 8, len(data))  # initialized_size = whole file
    if len(data) > memory_size:
        raise SystemExit(f"App is {len(data)} bytes but --memory is only {memory_size}; "
                          f"increase --memory (bss/stack need room too)")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    load, entry, init_size, mem_size = struct.unpack_from("<4I", data)
    print(f"Built {output}  ({len(data)} bytes)\n"
          f"  load=0x{load:X} entry=0x{entry:X} initialized={init_size} memory={mem_size}")
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("app_dir", type=Path, help="folder with your app's .c files")
    p.add_argument("-o", "--output", type=Path, required=True)
    p.add_argument("--load-address", type=lambda s: int(s, 0), default=DEFAULT_LOAD)
    p.add_argument("--memory", type=lambda s: int(s, 0), default=DEFAULT_MEMORY)
    p.add_argument("-I", "--include", type=Path, action="append", default=[])
    p.add_argument("-D", "--define", action="append", default=[], help="e.g. -D DX2_PROBE_NONCE=1234")
    args = p.parse_args()
    build(args.app_dir, args.output, args.load_address, args.memory, args.include, args.define)


if __name__ == "__main__":
    main()
