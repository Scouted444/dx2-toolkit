/* linker.ld - lays out a DX2 app bank with the 16-byte program header
 * first, matching the layout kpa-creator's ProgramHeader parser expects
 * and that every real DX2 .KPA sample we've examined uses: four u32
 * words (load_address, entry_address, initialized_size, memory_size),
 * then code.
 *
 * LOAD_ADDRESS and MEMORY_SIZE are provided on the command line
 * (-Wl,--defsym=LOAD_ADDRESS=... -Wl,--defsym=MEMORY_SIZE=...) by
 * tools/build_app.py so one script can build several app sizes.
 */

MEMORY {
  BANK (rwx) : ORIGIN = LOAD_ADDRESS, LENGTH = MEMORY_SIZE
}

SECTIONS {
  . = ORIGIN(BANK);

  .header : {
    LONG(LOAD_ADDRESS);     /* load_address */
    LONG(LOAD_ADDRESS + 0x10); /* entry_address: our own startup stub, right after the header */
    _initialized_size_patch = .;
    LONG(0);                /* initialized_size: patched after link, see tools/build_app.py */
    LONG(MEMORY_SIZE);      /* memory_size */
  } > BANK

  .text : {
    *(.text._start)        /* crt0 first, so entry_address is exactly right */
    *(.text*)
  } > BANK

  .rodata : { *(.rodata*) } > BANK
  .data   : { *(.data*) }   > BANK

  __bss_start__ = .;
  .bss (NOLOAD) : { *(.bss*) *(COMMON) } > BANK
  __bss_end__ = .;

  __memory_size__ = MEMORY_SIZE;
  __initialized_end__ = ADDR(.data) + SIZEOF(.data);

  /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.note*) }
}
