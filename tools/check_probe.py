#!/usr/bin/env python3
"""After installing a probe build and running it on the watch, pull the
.KPA back over USB and run this to check whether the marker changed - i.e.
whether custom native code actually executed on your hardware.

    python tools/check_probe.py build/probe.bin path/to/watch_copy.KPA

This does not need the watch's decoding key guessed correctly beyond what
kpa-creator already recovers automatically; it just finds the program bank
and compares bytes.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BEFORE = b"DX2-PROBE-BEFORE"
AFTER = b"DX2-PROBE-EXECUTED-OK!!"


def _load_kpa_creator():
    try:
        import kpa_creator  # noqa: F401
        return
    except ImportError:
        pass

    candidates = [
        ROOT.parent / "kpa-creator",
        ROOT / "kpa-creator",
        Path.cwd() / "kpa-creator",
    ]
    for candidate in candidates:
        if (candidate / "kpa_creator" / "__init__.py").is_file():
            sys.path.insert(0, str(candidate))
            try:
                import kpa_creator  # noqa: F401
                return
            except ImportError:
                continue

    sys.exit(
        "check_probe.py needs kpa-creator, and couldn't find it.\n\n"
        "Fix this with ONE of:\n"
        "  1) Clone it next to this folder:\n"
        "     git clone https://github.com/Scouted444/kpa-creator\n\n"
        "  2) Install it as a package instead:\n"
        '     pip install "kpa-creator @ git+https://github.com/Scouted444/kpa-creator"\n\n'
        f"Looked in: {', '.join(str(c) for c in candidates)}"
    )


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("probe_bin", type=Path, help="the build/probe.bin you installed")
    p.add_argument("device_kpa", type=Path, help="the .KPA read back from the watch after running the probe")
    args = p.parse_args()

    _load_kpa_creator()
    from kpa_creator.kpa import KPAFile

    built = args.probe_bin.read_bytes()
    offset = built.find(BEFORE)
    if offset < 0:
        raise SystemExit("This doesn't look like a probe build (marker not found in the file)")

    kpa = KPAFile.open(args.device_kpa)
    found = kpa.program()
    if found is None:
        raise SystemExit("No program bank found in that .KPA - wrong file?")
    data = found[0].data

    region = data[offset:offset + 64]
    if region.startswith(AFTER):
        nonce = int.from_bytes(region[len(AFTER):len(AFTER) + 4], "big")
        print(f"CONFIRMED: the marker changed to the executed pattern (nonce 0x{nonce:08X}).")
        print("Custom native code runs in this app slot on your watch.")
        return 0
    if region.startswith(BEFORE):
        print("NOT CONFIRMED: the marker is still the pre-run pattern.")
        print("Either the probe didn't run, or this platform doesn't alias writable")
        print("data onto the installed file the way DX3 research assumed. Don't trust")
        print("anything else in this SDK until this is sorted out.")
        return 1
    print("UNEXPECTED: found neither the before nor after pattern at that offset.")
    print("Region bytes:", region.hex(" "))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
