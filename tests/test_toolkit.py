"""Tests. Needs clang+lld+llvm-objcopy for the build_app tests (skipped if missing)."""
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from build_app import build as build_app
from kpa_creator.kpa import KPAFile
from kpa_creator.editing import replace_bank_with_file
from synthetic import make_kpa

import dx2tool

ROOT = Path(__file__).resolve().parents[1]
HAS_TOOLCHAIN = all(shutil.which(t) for t in ("clang", "ld.lld", "llvm-objcopy"))
needs_toolchain = pytest.mark.skipif(not HAS_TOOLCHAIN, reason="needs clang+lld+llvm-objcopy")


@pytest.fixture
def watch(tmp_path):
    """A fake watch drive: tmp_path/VTE_DATA/LL/APPS with two real-shaped apps."""
    apps = tmp_path / "VTE_DATA" / "LL" / "APPS"
    apps.mkdir(parents=True)
    for name, title in [("58-000000-200-001.KPA", "App One"), ("58-000000-200-002.KPA", "App Two")]:
        data, _ = make_kpa(seed=hash(name) & 0xFFFF, title=title)
        (apps / name).write_bytes(data)
    return tmp_path


@needs_toolchain
def test_build_probe_and_launcher(tmp_path):
    probe = build_app(ROOT / "apps" / "probe", tmp_path / "probe.bin", 0x7C0000, 0x8000, [], ["DX2_PROBE_NONCE=1"])
    data = probe.read_bytes()
    load, entry, init, mem = struct.unpack_from("<4I", data)
    assert (load, entry, mem) == (0x7C0000, 0x7C0010, 0x8000)
    assert init == len(data)
    assert b"DX2-PROBE-BEFORE" in data

    launcher = build_app(ROOT / "apps" / "launcher", tmp_path / "launcher.bin", 0x7C0000, 0x4000, [], [])
    load, entry, init, mem = struct.unpack_from("<4I", launcher.read_bytes())
    assert (load, entry, mem) == (0x7C0000, 0x7C0010, 0x4000)


@needs_toolchain
def test_probe_install_and_check_roundtrip(tmp_path):
    probe = build_app(ROOT / "apps" / "probe", tmp_path / "probe.bin", 0x7C0000, 0x8000, [], ["DX2_PROBE_NONCE=0x11223344"])
    raw, _ = make_kpa(seed=1, title="Host App")
    kpa = KPAFile(raw)
    replace_bank_with_file(kpa, 0x8000, probe.read_bytes())
    installed = kpa.save(tmp_path / "installed.KPA")

    # not yet "run": check_probe should report NOT CONFIRMED
    result = subprocess.run([sys.executable, str(ROOT / "tools" / "check_probe.py"),
                             str(probe), str(installed)], capture_output=True, text=True)
    assert result.returncode == 1 and "NOT CONFIRMED" in result.stdout

    # simulate the watch having run it: patch the marker in place
    k2 = KPAFile.open(installed)
    data = bytearray(k2.bank(0x8000).data)
    off = data.find(b"DX2-PROBE-BEFORE")
    after = b"DX2-PROBE-EXECUTED-OK!!"
    data[off:off + len(after)] = after
    data[off + len(after):off + len(after) + 4] = (0x11223344).to_bytes(4, "big")
    replace_bank_with_file(k2, 0x8000, bytes(data))
    k2.save(installed)

    result = subprocess.run([sys.executable, str(ROOT / "tools" / "check_probe.py"),
                             str(probe), str(installed)], capture_output=True, text=True)
    assert result.returncode == 0 and "CONFIRMED" in result.stdout and "0x11223344" in result.stdout


def test_dx2tool_list_backup_restore(watch, capsys):
    assert dx2tool.main(["list", "--drive", str(watch)]) == 0
    out = capsys.readouterr().out
    assert "App One" in out and "App Two" in out

    backup_dir = watch.parent / "backup1"
    assert dx2tool.main(["backup", "--drive", str(watch), "-o", str(backup_dir)]) == 0
    assert len(list(backup_dir.glob("*.KPA"))) == 2

    apps = watch / "VTE_DATA" / "LL" / "APPS"
    assert dx2tool.main(["rename", "--drive", str(watch), "58-000000-200-001.KPA", "Renamed",
                        "--backup-dir", str(watch.parent / "autob")]) == 0
    assert KPAFile.open(apps / "58-000000-200-001.KPA").title == "Renamed"

    assert dx2tool.main(["restore", "--drive", str(watch), str(backup_dir / "58-000000-200-001.KPA")]) == 0
    assert KPAFile.open(apps / "58-000000-200-001.KPA").title == "App One"


def test_dx2tool_install_guards_against_app_id_mismatch(watch, tmp_path):
    apps = watch / "VTE_DATA" / "LL" / "APPS"
    other, _ = make_kpa(seed=99, title="Someone Else")
    other = bytearray(other)
    other[0x23F:0x250] = b"58-000000-200-777"  # synthetic.make_kpa always uses the same app_id otherwise
    src = tmp_path / "other.KPA"
    src.write_bytes(bytes(other))

    assert dx2tool.main(["install", "--drive", str(watch), str(src),
                        "--as", "58-000000-200-001.KPA"]) == 1  # app ID differs, no --force
    assert KPAFile.open(apps / "58-000000-200-001.KPA").title == "App One"  # unchanged

    assert dx2tool.main(["install", "--drive", str(watch), str(src),
                        "--as", "58-000000-200-001.KPA", "--force",
                        "--backup-dir", str(tmp_path / "b")]) == 0
    assert KPAFile.open(apps / "58-000000-200-001.KPA").title == "Someone Else"


def test_dx2tool_requires_vte_data_folder(tmp_path):
    assert dx2tool.main(["list", "--drive", str(tmp_path)]) == 1


@needs_toolchain
def test_dx2tool_install_probe_and_launcher_end_to_end(watch, tmp_path):
    build_dir = tmp_path / "build"
    assert dx2tool.main(["install-probe", "--drive", str(watch), "58-000000-200-001.KPA",
                        "--build-dir", str(build_dir), "--backup-dir", str(tmp_path / "b1"),
                        "--nonce", "0xAA"]) == 0
    apps = watch / "VTE_DATA" / "LL" / "APPS"
    assert KPAFile.open(apps / "58-000000-200-001.KPA").program()[1].initialized_size == \
        len((build_dir / "probe.bin").read_bytes())

    assert dx2tool.main(["install-launcher", "--drive", str(watch), "58-000000-200-002.KPA",
                        "--name", "Menu", "--build-dir", str(build_dir),
                        "--backup-dir", str(tmp_path / "b2")]) == 0
    k = KPAFile.open(apps / "58-000000-200-002.KPA")
    assert k.title == "Menu" and k.md5_ok and k.key_verified
