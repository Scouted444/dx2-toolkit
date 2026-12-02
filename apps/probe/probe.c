/* probe - the one app in this toolkit you should build and try FIRST.
 *
 * It calls NO OS API at all (every API table offset in this SDK is
 * UNVERIFIED for DX2 - see sdk/include/dx2_abi.h) and does nothing visible.
 * All it does is write a 64-byte marker into its own static data at a
 * fixed, known offset, then return immediately to the loader.
 *
 * Why this is useful: on several embedded platforms like this one, a
 * program's writable data lives in the same flash storage it was loaded
 * from (there's no separate RAM copy-on-write step) - this is the working
 * theory documented by the vtechvibes project for the DX3, who confirmed
 * it by exactly this technique: install a probe, run it, then read the
 * installed .KPA back over USB and check whether the marker bytes changed.
 *
 * tools/check_probe.py automates the "did it change" check for you. If the
 * marker is NOT present after running this on your watch, that's useful
 * information too - it means either custom code isn't executing in this
 * slot, or the "data aliases storage" theory doesn't hold for DX2 - and no
 * further SDK feature in this toolkit should be trusted until that's sorted
 * out, since everything else assumes code execution is possible at all.
 */
#include <stdint.h>

#define MARKER_SIZE 64

/* Keep this in .data (not .bss) so it has real file bytes before the
 * marker is written - check_probe.py looks for the BEFORE pattern turning
 * into the AFTER pattern, which also rules out a false positive from
 * freshly-zeroed memory that merely looks nonzero by chance. */
volatile uint8_t dx2_probe_marker[MARKER_SIZE] = {
    'D','X','2','-','P','R','O','B','E','-','B','E','F','O','R','E',
    1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,
    1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,
    1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,
};

#ifndef DX2_PROBE_NONCE
#define DX2_PROBE_NONCE 0
#endif

void dx2_main(void) {
    const char tag[] = "DX2-PROBE-EXECUTED-OK!!";
    for (unsigned i = 0; i < sizeof(tag); i++) {
        dx2_probe_marker[i] = (uint8_t)tag[i];
    }
    /* Build-specific nonce so a stale earlier install can't be mistaken
     * for this exact build having run. */
    uint32_t nonce = DX2_PROBE_NONCE;
    dx2_probe_marker[sizeof(tag) + 0] = (uint8_t)(nonce >> 24);
    dx2_probe_marker[sizeof(tag) + 1] = (uint8_t)(nonce >> 16);
    dx2_probe_marker[sizeof(tag) + 2] = (uint8_t)(nonce >> 8);
    dx2_probe_marker[sizeof(tag) + 3] = (uint8_t)(nonce);
    /* return - crt0 jumps back to the loader's return address */
}
