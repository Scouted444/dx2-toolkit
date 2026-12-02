# What's confirmed, what's borrowed, what's guessed

Three tiers, used consistently across this repo's code comments and docs.

## CONFIRMED (by this toolkit, against 5 real DX2 `.KPA` files)

These came from `kpa-creator`'s own analysis (see that repo's
`docs`/`README`), cross-checked here:

- Container format: `VTKiDi` signature, payload offset at file offset
  `0x00D`, bank tables at `0x600`/`0x680`, scrambled payload from `0xA00`.
- The scrambling: each payload word is `plain ^ key[word % 128] ^
  (file_offset / 512)`, with a per-package key recoverable from the
  package's own zero-filled sectors.
- Program bank header: four `u32` words - `load_address`, `entry_address`,
  `initialized_size`, `memory_size` - then code. Every one of the 5 samples
  has `load_address = 0x007C0000`.
- Text banks (one per language), icon bank layout (BGRA8888, 64x64 tiles).

All of this is exercised by `kpa-creator`'s test suite against real files,
and by this toolkit's own tests packaging an SDK-built binary into a real
sample and reading it back.

## BORROWED (from third-party research against a *different* watch)

Everything in `sdk/include/dx2_abi.h` beyond the program header - the OS
API table offset (`0x6B0`), the file I/O and graphics/input function slots,
the touch/key event encoding - comes from the
[vtechvibes](https://github.com/geopalmsolutions/vtechvibes) project's
public research notes (`docs/REVERSE_ENGINEERING.md`,
`docs/ARCHITECTURE.md` in that repo), which document reverse-engineering a
**KidiZoom Smartwatch DX3**, not a DX2.

That project physically confirmed (their own devlog, with an owner who had
the hardware) that:
- a modified program bank can execute in place of an existing app's code
  (their "probe" marker technique, which this toolkit's own `apps/probe`
  copies the *idea* of, not the code),
  and that writing to a fixed static buffer in the program's own data shows
  up when the installed file is read back over USB afterward - meaning (on
  their DX3) a program's writable data appears to alias the same storage it
  was loaded from;
- their Brick Breaker/2048/BITFALL mini-games, using the graphics/input API
  offsets listed in `dx2_abi.h`, ran and were playable.

**None of that was re-confirmed against a DX2.** The one hardware fact we
*do* have that differs between the two: the DX3 reference program in that
research loads at `0x00500000`; every real DX2 sample we've examined loads
at `0x007C0000`. Different load address doesn't necessarily mean a
different API table layout, but it's a concrete reason not to assume the
rest carries over unchanged either.

## GUESSED (choices this toolkit made that aren't "the" platform's actual behavior)

- `sdk/linker.ld` and `sdk/src/crt0.s` define *our own* program layout for
  code we compile from scratch - entry immediately follows the 16-byte
  header, our own stack is carved out of the top of `memory_size`, `.bss`
  is zeroed by our own startup code rather than assumed pre-zeroed. These
  are reasonable, conservative choices for new code, not something inferred
  from a real app (real shipped DX2 program banks we decoded have their
  entry point well past their own header, e.g. `+0xA4`, presumably because
  they link against some vendor startup/runtime glue this toolkit doesn't
  have and doesn't need - our own fresh binaries don't need to match that).
- The launcher's safety timeout (`DX2_LAUNCHER_TIMEOUT_FRAMES`) and
  10-frame "no events seen yet" bailout are our own precaution, not a
  documented platform behavior.

## How to help turn BORROWED/GUESSED into CONFIRMED

The honest next step is calibration against a real DX2 firmware dump (not
assumption from the DX3), the same way the DX3 numbers above were derived:
find the same handful of function signatures (graphics setup, event poll,
etc.) in your own watch's firmware/bootloader image if you can obtain one,
and record the real offsets. `docs/HARDWARE_TESTING.md` describes a safer,
incremental way to get partial signal even without a full dump, by watching
how the probe and launcher behave.
