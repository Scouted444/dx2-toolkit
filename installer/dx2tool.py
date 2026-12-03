#!/usr/bin/env python3
"""dx2tool - manage apps on a VTech KidiZoom Smartwatch DX2 over USB.

This needs no exploit: the watch just runs whatever valid .KPA sits in
VTE_DATA\\LL\\APPS, under the name it was given. Everything this tool does
is file management on that USB drive, backed by kpa-creator for anything
that edits a package's contents.

    dx2tool list --drive D:\\
    dx2tool backup --drive D:\\ -o backups\\
    dx2tool install my_app.KPA --drive D:\\
    dx2tool restore backups\\2026-...\\ --drive D:\\
    dx2tool rename --drive D:\\ 58-193802-200-705.KPA "Clock Fun"
    dx2tool install-launcher --drive D:\\ --target 58-193802-200-705.KPA --name "My Menu"

Every command that changes a file on the watch backs up what it's about
to overwrite first (into --backup-dir, default ./dx2_backups), unless you
pass --no-backup.
"""
from __future__ import annotations

import argparse
import datetime
import shutil
import string
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_kpa_creator():
    """Make kpa_creator importable, trying the usual places before giving up.

    This only matters if kpa-creator wasn't `pip install`-ed: a plain
    `import kpa_creator` already works in that case and none of this runs.
    Otherwise we try the dev checkout layouts people actually end up with
    (sibling folder, nested folder, current directory) before failing with
    a message that says exactly what to do, instead of a bare traceback.
    """
    try:
        import kpa_creator  # noqa: F401
        return
    except ImportError:
        pass

    candidates = [
        ROOT.parent / "kpa-creator",      # sibling checkout (what the README shows)
        ROOT / "kpa-creator",             # kpa-creator cloned inside dx2-toolkit
        Path.cwd() / "kpa-creator",       # running from a parent folder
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
        "dx2tool needs kpa-creator, and couldn't find it.\n\n"
        "Fix this with ONE of:\n"
        "  1) Clone it next to this folder, so you have:\n"
        "       .../kpa-creator/\n"
        "       .../dx2-toolkit/\n"
        "     git clone https://github.com/Scouted444/kpa-creator\n\n"
        "  2) Install it as a package instead:\n"
        '     pip install "kpa-creator @ git+https://github.com/Scouted444/kpa-creator"\n\n'
        f"Looked in: {', '.join(str(c) for c in candidates)}"
    )


_load_kpa_creator()

from kpa_creator.kpa import KPAError, KPAFile  # noqa: E402
from kpa_creator.editing import replace_bank_with_file, set_icon_file  # noqa: E402

__version__ = "1.0.0"

APPS_SUBPATH = Path("VTE_DATA") / "LL" / "APPS"


class ToolError(Exception):
    pass


def apps_folder(drive: Path) -> Path:
    folder = drive / APPS_SUBPATH
    if not folder.is_dir():
        raise ToolError(f"{folder} doesn't exist - is {drive} really the watch's drive? "
                        f"(pass the drive letter/mount point, not the APPS folder itself)")
    return folder


def detect_drives() -> list[Path]:
    """Best-effort: Windows drive letters that contain VTE_DATA\\LL\\APPS.
    Always pass --drive explicitly if this finds nothing or the wrong thing."""
    found = []
    if sys.platform == "win32":
        for letter in string.ascii_uppercase:
            drive = Path(f"{letter}:/")
            try:
                if (drive / APPS_SUBPATH).is_dir():
                    found.append(drive)
            except OSError:
                continue
    return found


def cmd_detect(args) -> int:
    drives = detect_drives()
    if not drives:
        print("No watch drive auto-detected. Pass --drive explicitly to other commands "
              "(look for the drive with a VTE_DATA folder in a file browser).")
        return 1
    for d in drives:
        print(d)
    return 0


def cmd_list(args) -> int:
    folder = apps_folder(args.drive)
    files = sorted(folder.glob("*.[Kk][Pp][Aa]"))
    if not files:
        print(f"No .KPA files found in {folder}")
        return 0
    for f in files:
        try:
            k = KPAFile.open(f)
            flag = "" if k.key_verified and k.md5_ok else "  [COULD NOT FULLY VERIFY]"
            print(f"{f.name:30}  {k.title or '(no title)':25}  {k.app_id}{flag}")
        except KPAError as exc:
            print(f"{f.name:30}  (could not read: {exc})")
    return 0


def _backup_dir(args) -> Path:
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    return Path(args.backup_dir) / stamp


def cmd_backup(args) -> int:
    folder = apps_folder(args.drive)
    dest = Path(args.output) if args.output else _backup_dir(args)
    dest.mkdir(parents=True, exist_ok=False)
    count = 0
    for f in folder.glob("*.[Kk][Pp][Aa]"):
        shutil.copy2(f, dest / f.name)
        count += 1
    print(f"Backed up {count} app(s) to {dest}")
    return 0


def _backup_one(args, path: Path) -> Path | None:
    if args.no_backup:
        return None
    dest = _backup_dir(args)
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / path.name
    shutil.copy2(path, out)
    print(f"  (backed up the current {path.name} to {out})")
    return out


def cmd_restore(args) -> int:
    folder = apps_folder(args.drive)
    source = Path(args.backup)
    files = sorted(source.glob("*.[Kk][Pp][Aa]")) if source.is_dir() else [source]
    if not files:
        raise ToolError(f"No .KPA files found at {source}")
    for f in files:
        shutil.copy2(f, folder / f.name)
        print(f"Restored {f.name}")
    return 0


def cmd_install(args) -> int:
    folder = apps_folder(args.drive)
    source = Path(args.file)
    k = KPAFile.open(source)  # just to validate it's a real package before copying
    name = args.as_name or source.name
    dest = folder / name
    if dest.exists():
        existing = KPAFile.open(dest)
        if existing.app_id != k.app_id and not args.force:
            raise ToolError(f"{dest.name} already exists with a different app ID "
                            f"({existing.app_id} vs {k.app_id}). The watch matches apps by file "
                            f"name, so overwriting could confuse it. Pass --force if you're sure, "
                            f"or --as to use a different file name.")
        _backup_one(args, dest)
    shutil.copy2(source, dest)
    print(f"Installed {source.name} as {dest} ({k.title or k.app_id})")
    return 0


def cmd_rename(args) -> int:
    folder = apps_folder(args.drive)
    path = folder / args.file
    k = KPAFile.open(path)
    old = k.title
    k.set_title(args.name)
    _backup_one(args, path)
    k.save(path)
    print(f"Renamed {args.file}: '{old}' -> '{args.name}'")
    return 0


def cmd_set_icon(args) -> int:
    folder = apps_folder(args.drive)
    path = folder / args.file
    k = KPAFile.open(path)
    set_icon_file(k, args.image)
    _backup_one(args, path)
    k.save(path)
    print(f"Icon updated for {args.file}")
    return 0


def _build_app(app_dir: Path, output: Path, *, memory: int, defines: list[str]) -> Path:
    build_script = ROOT / "tools" / "build_app.py"
    if not build_script.is_file():
        raise ToolError(
            "This command needs the full dx2-toolkit source checkout (not just the "
            "packaged .exe), plus a clang/lld/llvm toolchain, to cross-compile the "
            "ARM app first. See docs/BUILDING.md."
        )
    cmd = [sys.executable, str(build_script), str(app_dir),
           "-o", str(output), "--memory", str(memory)]
    for d in defines:
        cmd += ["-D", d]
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError as exc:
        raise ToolError(
            f"Couldn't run the build step ({exc}). You need clang, lld and llvm "
            "installed and on PATH - see docs/BUILDING.md."
        ) from exc
    return output


def cmd_install_probe(args) -> int:
    """Build and install apps/probe into an existing app's program bank,
    for confirming code execution before trusting anything bigger. See
    apps/probe/probe.c and tools/check_probe.py."""
    folder = apps_folder(args.drive)
    path = folder / args.target
    k = KPAFile.open(path)
    nonce = args.nonce if args.nonce is not None else int(datetime.datetime.now().timestamp())
    built = _build_app(ROOT / "apps" / "probe", Path(args.build_dir) / "probe.bin",
                       memory=args.memory, defines=[f"DX2_PROBE_NONCE={nonce}"])
    replace_bank_with_file(k, args.bank, built.read_bytes())
    _backup_one(args, path)
    k.save(path)
    print(f"Probe installed into {args.target} (nonce 0x{nonce:08X}).\n"
          f"Run it on the watch, pull {args.target} back over USB, then:\n"
          f"  python tools/check_probe.py {built} path\\to\\pulled\\{args.target}")
    return 0


def cmd_install_launcher(args) -> int:
    folder = apps_folder(args.drive)
    path = folder / args.target
    k = KPAFile.open(path)
    built = _build_app(ROOT / "apps" / "launcher", Path(args.build_dir) / "launcher.bin",
                       memory=args.memory, defines=[])
    replace_bank_with_file(k, args.bank, built.read_bytes())
    if args.name:
        k.set_title(args.name)
    if args.icon:
        set_icon_file(k, args.icon)
    _backup_one(args, path)
    k.save(path)
    print(f"EXPERIMENTAL launcher installed into {args.target}. Confirm apps/probe works on your "
          f"watch before relying on this - see docs/HARDWARE_TESTING.md.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dx2tool", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"dx2tool {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    def with_drive(sp):
        sp.add_argument("--drive", type=Path, required=True,
                        help=r"the watch's drive letter/mount point, e.g. D:\ (not the APPS folder)")

    def with_backup(sp):
        sp.add_argument("--backup-dir", default="dx2_backups")
        sp.add_argument("--no-backup", action="store_true", help="skip the automatic backup (not recommended)")

    sp = sub.add_parser("detect", help="find a connected watch drive (Windows only; use --drive elsewhere)")
    sp.set_defaults(func=cmd_detect)

    sp = sub.add_parser("list", help="list installed apps")
    with_drive(sp)
    sp.set_defaults(func=cmd_list)

    sp = sub.add_parser("backup", help="copy every installed app somewhere safe")
    with_drive(sp)
    sp.add_argument("-o", "--output", help="default: dx2_backups/<timestamp>/")
    sp.set_defaults(func=cmd_backup)

    sp = sub.add_parser("restore", help="copy backed-up app(s) back onto the watch")
    with_drive(sp)
    sp.add_argument("backup", help="a backup folder, or a single .KPA file")
    sp.set_defaults(func=cmd_restore)

    sp = sub.add_parser("install", help="copy a .KPA onto the watch")
    with_drive(sp)
    with_backup(sp)
    sp.add_argument("file")
    sp.add_argument("--as", dest="as_name", help="install under a different file name")
    sp.add_argument("--force", action="store_true", help="allow overwriting a different app's slot")
    sp.set_defaults(func=cmd_install)

    sp = sub.add_parser("rename", help="rename an app already on the watch")
    with_drive(sp)
    with_backup(sp)
    sp.add_argument("file")
    sp.add_argument("name")
    sp.set_defaults(func=cmd_rename)

    sp = sub.add_parser("set-icon", help="change an installed app's icon")
    with_drive(sp)
    with_backup(sp)
    sp.add_argument("file")
    sp.add_argument("image")
    sp.set_defaults(func=cmd_set_icon)

    sp = sub.add_parser("install-probe", help="build+install the hardware-confirmation probe (do this first)")
    with_drive(sp)
    with_backup(sp)
    sp.add_argument("target", help="an installed app's file name whose program bank will be replaced")
    sp.add_argument("--bank", type=lambda s: int(s, 16), default=0x8000)
    sp.add_argument("--memory", type=lambda s: int(s, 0), default=0x8000)
    sp.add_argument("--build-dir", default="build")
    sp.add_argument("--nonce", type=lambda s: int(s, 0))
    sp.set_defaults(func=cmd_install_probe)

    sp = sub.add_parser("install-launcher", help="EXPERIMENTAL: build+install the custom menu")
    with_drive(sp)
    with_backup(sp)
    sp.add_argument("target")
    sp.add_argument("--bank", type=lambda s: int(s, 16), default=0x8000)
    sp.add_argument("--memory", type=lambda s: int(s, 0), default=0x4000)
    sp.add_argument("--build-dir", default="build")
    sp.add_argument("--name", help="also rename the app")
    sp.add_argument("--icon", help="also set its icon to this picture")
    sp.set_defaults(func=cmd_install_launcher)

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ToolError, KPAError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
