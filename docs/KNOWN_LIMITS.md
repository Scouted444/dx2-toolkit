# What isn't solved here

- **Custom firmware / bootloader replacement.** Nothing here touches the
  bootloader, and there's no publicly documented flashing or recovery
  exploit for this watch that this toolkit's research turned up. Two public
  projects that advertise work in this direction -
  [KidiCFW](https://github.com/awesomecfw/KidiCFW) and
  [Kidizoom Unleashed CFW](https://github.com/HowToFix12342/Kidizoom-Unleashed-CFW) -
  both describe their tools as unreleased/in development, and comparing a
  sample pair of files from KidiCFW shows only a small identity-string
  change (see `kpa-creator`'s `inspect_community_packages.py`), not evidence
  of a working independent-firmware exploit. If one exists publicly by the
  time you read this, it isn't integrated here.
- **A true "parental control" bypass.** As far as this toolkit's research
  found, the DX2 doesn't have a separate content-filtering/kid-mode system
  to defeat in the way a tablet or phone does - it's a fixed, offline app
  library with no browser or social features at all. "Installing unofficial
  apps freely" (which this toolkit does, confirmed) is functionally most of
  what "unlock the kid restrictions" would mean on this specific hardware.
- **Launching other installed apps from a custom launcher.** Nothing
  documents a syscall for one app to start another; `apps/launcher` is one
  compiled binary containing several of *your own* mini-apps chosen when
  you build it, not a live app switcher.
- **Everything in `sdk/include/dx2_abi.h` beyond the program header**, for
  DX2 specifically - see `docs/REVERSE_ENGINEERING.md`.
- **Any of this on a DX3 or other model.** This toolkit's confirmed parts
  were tested only against DX2 `.KPA` files.

If you solve any of these, a pull request (or even just a writeup/issue) is
very welcome - this file should get shorter over time, not stay accurate
forever.
