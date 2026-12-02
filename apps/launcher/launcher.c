/* launcher - an EXPERIMENTAL custom home-screen/menu for one DX2 app slot.
 *
 * READ THIS FIRST: this uses the UNVERIFIED-for-DX2 graphics/input API
 * offsets in the SDK (see sdk/include/dx2_abi.h). Build and confirm
 * apps/probe on your own hardware before ever installing this. If the
 * offsets are wrong, this can hang the watch in this app's slot - that is
 * why the installer always backs up the original app first (see
 * installer/README or `dx2tool backup`), so you can always restore it.
 *
 * WHAT THIS ACTUALLY IS: a single compiled program containing several of
 * YOUR OWN mini-apps ("cards"), shown as a grid you tap to switch between
 * - the same approach the vtechvibes project used on a DX3. It does not,
 * and currently cannot, launch OTHER installed .KPA apps from inside this
 * UI - there is no documented syscall for one app to start another, so
 * "replacing the home screen" here means replacing what ONE app slot shows
 * and does, with everything it can do compiled in ahead of time. Installing
 * more apps (including more copies of this with different cards) is still
 * done over USB with installer/dx2tool.py - no exploit is needed for that
 * part; the watch just runs whatever valid .KPA has a given file name.
 *
 * Safety: if no real touch/key event is ever seen (e.g. because the event
 * API offset turns out to be wrong for your firmware), this returns to the
 * loader on its own after DX2_LAUNCHER_TIMEOUT_FRAMES frames instead of
 * spinning forever, so a bad build can't permanently strand the watch in
 * this app.
 */
#include <stdint.h>
#include "dx2_abi.h"
#include "dx2_gfx.h"
#include "dx2_input.h"

#ifndef DX2_LAUNCHER_TIMEOUT_FRAMES
#define DX2_LAUNCHER_TIMEOUT_FRAMES 3000   /* ~100s if delay(ms=33) holds, UNVERIFIED pacing */
#endif

#define CARD_COUNT 4
#define GRID 2
#define MARGIN 8
#define CARD_SIZE ((DX2_SCREEN_W - MARGIN * (GRID + 1)) / GRID)

typedef struct {
    const char *name;   /* not rendered yet - no font asset pipeline in this toolkit yet */
    uint16_t color;
    uint16_t selected_color;
} card_t;

static card_t cards[CARD_COUNT];
static int selected = -1;

static void init_cards(void) {
    cards[0] = (card_t){"Card A", dx2_rgb555(6, 6, 20), dx2_rgb555(10, 10, 31)};
    cards[1] = (card_t){"Card B", dx2_rgb555(20, 6, 6), dx2_rgb555(31, 10, 10)};
    cards[2] = (card_t){"Card C", dx2_rgb555(6, 20, 6), dx2_rgb555(10, 31, 10)};
    cards[3] = (card_t){"Card D", dx2_rgb555(20, 20, 6), dx2_rgb555(31, 31, 10)};
}

static void draw_menu(dx2_layer_t *layer) {
    dx2_fill_rect(layer, 0, 0, DX2_SCREEN_W, DX2_SCREEN_H, dx2_rgb555(2, 2, 2));
    for (int i = 0; i < CARD_COUNT; i++) {
        int col = i % GRID, row = i / GRID;
        int x = MARGIN + col * (CARD_SIZE + MARGIN);
        int y = MARGIN + row * (CARD_SIZE + MARGIN);
        uint16_t color = (i == selected) ? cards[i].selected_color : cards[i].color;
        dx2_fill_rect(layer, x, y, CARD_SIZE, CARD_SIZE, color);
    }
}

static int card_at(int x, int y) {
    for (int i = 0; i < CARD_COUNT; i++) {
        int col = i % GRID, row = i / GRID;
        int cx = MARGIN + col * (CARD_SIZE + MARGIN);
        int cy = MARGIN + row * (CARD_SIZE + MARGIN);
        if (dx2_point_in_rect(x, y, cx, cy, CARD_SIZE, CARD_SIZE)) return i;
    }
    return -1;
}

void dx2_main(void) {
    uint32_t base = DX2_LOAD_ADDRESS;
    dx2_gfx_t gfx;
    dx2_input_t input;
    dx2_gfx_init(&gfx, base);
    dx2_input_init(&input, base);
    init_cards();

    if (gfx.mem_setup) gfx.mem_setup();
    void *pixels = gfx.buffer_lookup ? gfx.buffer_lookup(0) : (void *)0;
    dx2_layer_t layer;
    if (gfx.layer_setup) gfx.layer_setup(&layer, DX2_SCREEN_W, DX2_SCREEN_H, DX2_FORMAT_RGB555, pixels);
    else { layer.width = DX2_SCREEN_W; layer.height = DX2_SCREEN_H; layer.pixels = pixels; }

    int frames = 0;
    int saw_any_event = 0;
    while (frames++ < DX2_LAUNCHER_TIMEOUT_FRAMES) {
        uint32_t raw = input.poll ? input.poll() : 0;
        if (raw) {
            saw_any_event = 1;
            dx2_event_t e = dx2_decode_event(raw);
            if (e.kind == DX2_KEY_HOME) break;
            if (e.kind == DX2_TOUCH_PRESS) {
                int hit = card_at(e.x, e.y);
                if (hit >= 0) selected = hit;
            }
        }
        draw_menu(&layer);
        if (gfx.present) gfx.present(&layer);
        if (gfx.delay) gfx.delay(33);
        if (frames > 10 && !saw_any_event) {
            /* Nothing at all came through event_poll in the first ten
             * frames - either this install has no input yet or the event
             * API offset is wrong. Exit early rather than sit in a blank
             * screen until the full timeout. */
            break;
        }
    }
}
