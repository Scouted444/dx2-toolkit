# dx2-toolkit

A community toolkit for the **VTech KidiZoom Smartwatch DX2** (and probably
DX3, untested): install your own apps, replace one app's icon/name/menu with
something of your own, and a small SDK for writing native code for it.

**Read this whole README before using anything here on a real watch.** Some
of this is solid and backed by testing against real app files; some of it is
experimental and has never been run on physical hardware by anyone involved
in writing this toolkit. The two are clearly labeled throughout, and you
should trust them very differently.

## What actually works today (tested against 5 real DX2 app files)

- **Install any app** by copying a valid `.KPA` into the watch's
  `VTE_DATA\LL\APPS` folder over USB, under the right file name. This is how
  the watch has always installed apps (it's how VTech's own Learning Lodge
  does it) - **no exploit is needed for this part.** `installer/dx2tool.py`
  automates it, with automatic backups and safety checks.
- **Rename any installed app** and **change its icon** to any picture. This
  rewrites the app's own text/icon resources - it's the same technique
  [kpa-creator](https://github.com/Scouted444/kpa-creator) (this toolkit's
  sister project) uses, verified to rebuild real app files byte-for-byte and
  to reopen correctly after editing.
- **Back up and restore** everything in one command before you touch
  anything.

This alone gets you most of "install unofficial apps freely" and lets you
give an existing app a new name/icon - a real, working first step, even
before anything below.

## What's experimental (built, compiles, never run on real hardware)

- **A native-code SDK** (`sdk/`) for writing your own ARM programs that run
  *in place of* an existing app's code, using a cross-compiler toolchain
  (clang + lld) that's set up and tested to produce correctly-shaped output.
- **A probe app** (`apps/probe`) that does nothing except prove whether
  custom code executes at all in an app slot on your specific watch -
  **always try this first**, see `docs/HARDWARE_TESTING.md`.
- **A custom menu/launcher** (`apps/launcher`) - a single program containing
  several of your own mini-apps shown as a tappable grid, replacing what one
  app slot does. This is the realistic shape of "replace the home screen"
  achievable here: it replaces one app's behavior with code you wrote and
  compiled in ahead of time, not a system-wide launcher that can load
  arbitrary future apps on the fly (nothing we've found documents a way for
  one app to start another on this platform).

Everything in this tier calls through **function pointer offsets that have
not been confirmed for the DX2** - they come from third-party research
against a *different* watch (the DX3). See `docs/REVERSE_ENGINEERING.md` for
exactly what's confirmed, what's borrowed, and why. If those offsets are
wrong, code built with this SDK can hang or crash the app it's installed
into - recoverable with your backup, but you should expect to need it.

## What this does *not* do

- **It is not a kids-mode toggle.** The DX2 doesn't have a separate
  "parental lock" layer to defeat - its whole restriction is "only runs the
  apps VTech shipped," which the installer above already gets around.
  There's no browser, social features, or other kid-safety system on this
  hardware to unlock.
- **It is not custom firmware.** Nothing here touches the bootloader or
  replaces the OS. That would need a flashing/recovery exploit, and as far
  as this toolkit's research found, nobody has published one for this
  watch - see `docs/KNOWN_LIMITS.md`.
- **There's a community-reported hidden/dev menu** reachable with a button
  combo - this is a physical button sequence, not something this toolkit
  installs, and it's an unverified forum report, not something confirmed
  here. See `docs/DEV_MENU.md`.

## Getting started

**Windows, no Python needed:** grab `dx2tool.exe` from the latest build's
[Actions artifacts](https://github.com/Scouted444/dx2-toolkit/actions) (or a
tagged [release](https://github.com/Scouted444/dx2-toolkit/releases), once one
exists) and run it from a terminal, e.g. `dx2tool.exe list --drive D:\`. It
bundles kpa-creator, so no sibling checkout or pip install is needed - but it
only covers the no-exploit commands (`list`/`backup`/`restore`/`install`/
`rename`/`set-icon`). `install-probe`/`install-launcher` need the full source
checkout and a clang/lld/llvm toolchain, since those cross-compile ARM code
first - see below.

**From source (any OS, needed for `install-probe`/`install-launcher`):**

```
git clone https://github.com/Scouted444/kpa-creator      # sister project; this depends on it
git clone https://github.com/Scouted444/dx2-toolkit
cd dx2-toolkit
pip install -r requirements.txt   # just points at the kpa-creator checkout above

# Safe, confirmed-working features:
python installer/dx2tool.py backup --drive D:\
python installer/dx2tool.py list --drive D:\
python installer/dx2tool.py install my_app.KPA --drive D:\
python installer/dx2tool.py rename --drive D:\ 58-193802-200-705.KPA "My App"

# Experimental - read docs/HARDWARE_TESTING.md first:
python installer/dx2tool.py install-probe --drive D:\ 58-193802-200-705.KPA
#   ... run it on the watch, pull the file back, then:
python tools/check_probe.py build/probe.bin path\to\pulled\58-193802-200-705.KPA
```

Building the SDK/apps yourself needs `clang` with an ARM backend and LLVM's
`lld`/`llvm-objcopy` (both ship together on Linux/macOS; on Windows use WSL,
or a standalone LLVM install - see `docs/BUILDING.md`).

## Docs

- `docs/HARDWARE_TESTING.md` - the order to try things in, starting from the probe
- `docs/REVERSE_ENGINEERING.md` - exactly what's confirmed vs. borrowed vs. guessed, with sources
- `docs/KNOWN_LIMITS.md` - what isn't solved (CFW, dev menu as software)
- `docs/DEV_MENU.md` - the community-reported button combo
- `docs/BUILDING.md` - toolchain setup

This is an unofficial fan project, not affiliated with or endorsed by VTech.
Always back up before experimenting, and expect to need that backup.
