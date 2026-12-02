/* dx2_abi.h - the DX2/DX3 "app" ABI: how the watch OS starts and talks to
 * a KPA program bank.
 *
 * PROVENANCE: everything in this file is taken from public, third-party
 * reverse-engineering notes (primarily the vtechvibes project's research
 * against a VTech KidiZoom Smartwatch DX3), not from anything verified
 * first-hand here. Two confidence levels are used throughout this SDK:
 *
 *   CONFIRMED   - physically observed to work on a real watch by someone
 *                 who had the hardware (cited where it matters).
 *   UNVERIFIED  - inferred from static analysis of firmware/packages, or
 *                 carried over from a DX3 reference onto DX2 packages that
 *                 were never tested. Load addresses differ between the
 *                 samples we've looked at (DX3 reference: 0x00500000; the
 *                 public DX2 .KPA samples this toolkit was built against:
 *                 0x007C0000) - so do NOT assume API table offsets found on
 *                 one firmware apply unchanged to another. Calibrate with
 *                 tools/find_api_table.py against your own watch's firmware
 *                 dump before trusting anything marked UNVERIFIED.
 *
 * Nothing in this SDK has been run on a physical watch by the author.
 * Always start with the probe app (apps/probe) and confirm it executes
 * (tools/check_probe.py) before building or trusting anything bigger.
 */
#ifndef DX2_ABI_H
#define DX2_ABI_H

#include <stdint.h>

/* --- Program header (CONFIRMED layout, from kpa-creator's own analysis of
 * five real DX2 .KPA samples - every one of them parses this way) ---
 *
 *   offset 0  u32 load_address      where the OS maps this bank before jumping in
 *   offset 4  u32 entry_address     where it jumps to (normally load_address + 0x10)
 *   offset 8  u32 initialized_size  bytes of code+data that follow this header
 *   offset 12 u32 memory_size       total RAM reserved (initialized_size + BSS)
 *
 * This SDK's linker script and crt0 assume this layout and build a bank that
 * starts with exactly these four words, matching every sample we've parsed.
 */

/* --- OS API table (UNVERIFIED for DX2: offsets below come from the DX3
 * FreeDraw reference in vtechvibes' notes; https://github.com/geopalmsolutions/vtechvibes
 * docs/REVERSE_ENGINEERING.md and docs/VIBES.md. The table lives at a fixed
 * offset from load_address and holds function pointers the OS fills in
 * before your entry point runs. Treat every slot below as a guess to be
 * confirmed, not a fact. ---
 */
#define DX2_API_TABLE_OFFSET 0x6B0u /* UNVERIFIED for DX2; CONFIRMED only for the DX3 reference */

/* File I/O (UNVERIFIED) */
#define DX2_API_OPEN   0xC18u
#define DX2_API_CLOSE  0xC1Cu
#define DX2_API_READ   0xC20u
#define DX2_API_WRITE  0xC24u
#define DX2_API_SEEK   0xC2Cu

/* Graphics / input / lifecycle, as used by vtechvibes' Brick Breaker/2048/
 * BITFALL (UNVERIFIED for DX2; the project's own notes say these were
 * physically confirmed to work on their DX3 unit) */
#define DX2_API_MEM_SETUP        0x12C0u
#define DX2_API_BUFFER_LOOKUP    0x12B4u
#define DX2_API_GFX_SETUP        0x235Cu
#define DX2_API_LAYER_SETUP      0x2398u
#define DX2_API_LAYER_CLEAR      0x23BCu
#define DX2_API_GFX_MODE         0x2360u
#define DX2_API_GFX_CONTEXT      0x2384u
#define DX2_API_CONTEXT_FLAG     0xF10u
#define DX2_API_APP_SERVICE      0x19FCu
#define DX2_API_EVENT_FLUSH      0x172Cu
#define DX2_API_ACTIVITY         0x2C18u
#define DX2_API_EVENT_POLL       0x1724u
#define DX2_API_EVENT_TRANSLATE  0x17D0u
#define DX2_API_PRESENT          0x2368u
#define DX2_API_DELAY            0x1250u
#define DX2_API_CLEANUP_A        0x1F1Cu
#define DX2_API_CLEANUP_B        0x1A20u

/* Touch/button event words (UNVERIFIED for DX2):
 *   0x30xxxxxx release, 0x31xxxxxx press, 0x33xxxxxx move
 *   low 12 bits = X, next 12 bits = Y
 *   Home key code 0x10E -> response 0xF0A10000
 *   Camera key code 0x104 -> response 0xF0A00002
 */
#define DX2_EVENT_RELEASE 0x30000000u
#define DX2_EVENT_PRESS   0x31000000u
#define DX2_EVENT_MOVE    0x33000000u
#define DX2_EVENT_X(word) ((word) & 0xFFFu)
#define DX2_EVENT_Y(word) (((word) >> 12) & 0xFFFu)

typedef void (*dx2_fn)(void);

/* Read a function pointer out of the API table at a given payload offset.
 * `offset` is relative to load_address, matching the numbers above. */
static inline dx2_fn dx2_api(uint32_t load_address, uint32_t offset) {
    return *(dx2_fn *)(load_address + offset);
}

#endif
