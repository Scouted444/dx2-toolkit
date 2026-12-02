# Testing this on a real watch

Nothing experimental in this toolkit has been run on physical hardware by
anyone who built it. This is the order to try things in, so a wrong guess
costs you the least.

## 0. Back up first

```
python installer/dx2tool.py backup --drive D:\ -o my_first_backup
```

Copy that backup folder somewhere off the watch entirely (another drive,
cloud storage). If anything below goes wrong, `dx2tool restore` from here
gets you back to exactly where you started.

## 1. Pick a disposable app slot

Pick an installed app you don't mind being unusable for a while (not one
you need working today). Everything below replaces that app's own program
code - the original is gone from the watch until you restore it.

## 2. Install and run the probe

```
python installer/dx2tool.py install-probe --drive D:\ 58-193802-200-705.KPA --nonce 0x1111AAAA
```

Eject the watch, unplug, and open that app. It does nothing visible - that's
expected, it calls no graphics or input APIs at all. Give it a second, then
go back (however this app slot's Home/back behavior normally works), replug
the watch over USB, and copy that same file back off:

```
copy D:\VTE_DATA\LL\APPS\58-193802-200-705.KPA pulled_back.KPA
python tools/check_probe.py build/probe.bin pulled_back.KPA
```

- **"CONFIRMED"** - custom native code executes in this app slot on your
  watch. You can move on to the launcher, expecting it to at least *run*
  (whether its graphics/input calls work is still a separate question).
- **"NOT CONFIRMED"** - either nothing ran, or this watch doesn't work the
  way the probe assumes (see `docs/REVERSE_ENGINEERING.md` for what that
  assumption is). Don't install anything bigger yet. Useful next steps:
  check whether the app even opened/closed normally (a crash vs. a silent
  no-op are different problems), and consider opening an issue describing
  exactly what happened - this is genuinely useful data for figuring out
  what's different about the DX2.
- **"UNEXPECTED"** - open an issue with the printed bytes; that's new
  information worth tracking down.

Restore the original app when you're done either way:

```
python installer/dx2tool.py restore --drive D:\ my_first_backup
```

## 3. Only after CONFIRMED: try the launcher

```
python installer/dx2tool.py install-launcher --drive D:\ 58-193802-200-705.KPA --name "Test Menu"
```

Expected behaviors, in order of how likely they are to work, roughly:

1. **Nothing happens / blank screen that returns on its own** after about
   ten frames - the launcher's built-in safety timeout kicked in because no
   input events were seen. This tells you input isn't working with the
   current offsets, independent of graphics.
2. **A colored grid appears but doesn't respond to touch** - graphics
   offsets are at least partially right, input offsets aren't.
3. **A colored grid appears and responds to touch** (cards highlight when
   tapped) - both are working. Pressing Home should return to the normal
   watch menu (or at minimum, the launcher exits after its timeout).
4. **The watch hangs, freezes, or needs a hard reset** - this means an API
   offset pointed at genuinely bad code and it crashed something lower-level
   than the app sandbox. Restore from backup. Please report this (with
   which watch model/firmware if you can find it) - it's important for
   anyone else trying this to know which offsets are actively unsafe, not
   just unconfirmed.

Whatever happens, **restore your backup** before relying on the watch for
anything else, and only reinstall the experimental build once you're
satisfied with what you saw.

## If you have a firmware dump

If your watch's storage ever exposes a raw OS/firmware image (some DX3
units' bootloader mode does, per community reports - untested here for
DX2), that can be used to re-derive the *actual* API table offsets for your
exact unit by searching for the same function signatures the DX3 research
in `docs/REVERSE_ENGINEERING.md` describes, rather than reusing its numbers
on faith. That calibration work isn't included in this toolkit yet because
it needs a real dump to develop and check against - if you get one, please
open an issue; this is exactly the kind of contribution that would turn the
"UNVERIFIED" tier of this toolkit into something trustworthy.
