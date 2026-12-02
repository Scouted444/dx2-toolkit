# Building

## Requirements

- Python 3.10+
- `clang` with an ARM backend, plus LLVM's `lld` and `llvm-objcopy`. On
  Debian/Ubuntu these all come with the standard `clang` package:
  ```
  sudo apt install clang lld llvm
  ```
  On macOS, Homebrew's `llvm` package includes them. On Windows, easiest is
  WSL (Windows Subsystem for Linux) with the same `apt install` above; a
  native LLVM-for-Windows install also works but isn't tested here.
- A checkout of [kpa-creator](https://github.com/Scouted444/kpa-creator)
  next to this repo (`installer/dx2tool.py` and `tools/check_probe.py`
  import it directly; see `requirements.txt`).

## Building an app

```
python tools/build_app.py apps/probe -o build/probe.bin
python tools/build_app.py apps/launcher -o build/launcher.bin --memory 0x4000
```

Each app is a folder of `.c` files under `apps/`; `build_app.py` compiles
them against `sdk/include`, links with `sdk/linker.ld` and `sdk/src/crt0.s`,
and produces a raw binary with the 16-byte program header already filled
in correctly (see `docs/REVERSE_ENGINEERING.md` for what that header is).

`--load-address` (default `0x7C0000`, matching every real DX2 sample this
toolkit has examined) and `--memory` (how much RAM your app's code+data+bss+
stack gets - too small and the build fails with a clear error; too large
and you're reserving more watch RAM than you need) are worth knowing about.

## Installing a build

Either hand the `.bin` to `kpa-creator`'s `replace-bank` command directly,
or use `installer/dx2tool.py`, which builds and installs together (see the
top-level README and `docs/HARDWARE_TESTING.md`).

## Writing your own app

Start from `apps/probe` (safe, no OS API calls) or copy `apps/launcher` as a
richer starting point. Your code needs one function:

```c
void dx2_main(void) {
    /* ... */
}
```

`sdk/src/crt0.s` calls this after zeroing `.bss` and setting up a stack
inside your app's reserved memory, and returns to the loader when it
returns. See `sdk/include/dx2_gfx.h` and `dx2_input.h` for the
(experimental, unverified-for-DX2) graphics/input wrappers.
