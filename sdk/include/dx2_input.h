/* dx2_input.h - EXPERIMENTAL input wrapper. UNVERIFIED for DX2, see
 * dx2_abi.h. Confirm apps/probe first. */
#ifndef DX2_INPUT_H
#define DX2_INPUT_H

#include <stdint.h>
#include "dx2_abi.h"

typedef uint32_t (*dx2_event_poll_fn)(void);
typedef void (*dx2_event_flush_fn)(void);

typedef struct {
    dx2_event_poll_fn poll;
    dx2_event_flush_fn flush;
} dx2_input_t;

typedef enum {
    DX2_TOUCH_NONE = 0,
    DX2_TOUCH_PRESS,
    DX2_TOUCH_MOVE,
    DX2_TOUCH_RELEASE,
    DX2_KEY_HOME,
    DX2_KEY_CAMERA,
    DX2_EVENT_OTHER,
} dx2_event_kind_t;

typedef struct {
    dx2_event_kind_t kind;
    int x, y;
    uint32_t raw;
} dx2_event_t;

static inline void dx2_input_init(dx2_input_t *in, uint32_t load_address) {
    in->poll = (dx2_event_poll_fn)dx2_api(load_address, DX2_API_EVENT_POLL);
    in->flush = (dx2_event_flush_fn)dx2_api(load_address, DX2_API_EVENT_FLUSH);
}

static inline dx2_event_t dx2_decode_event(uint32_t raw) {
    dx2_event_t e = {DX2_EVENT_OTHER, 0, 0, raw};
    uint32_t top = raw & 0xFF000000u;
    if (raw == 0xF0A10000u) { e.kind = DX2_KEY_HOME; return e; }
    if (raw == 0xF0A00002u) { e.kind = DX2_KEY_CAMERA; return e; }
    if (top == DX2_EVENT_PRESS)   { e.kind = DX2_TOUCH_PRESS; }
    else if (top == DX2_EVENT_MOVE)    { e.kind = DX2_TOUCH_MOVE; }
    else if (top == DX2_EVENT_RELEASE) { e.kind = DX2_TOUCH_RELEASE; }
    else { return e; }
    e.x = (int)DX2_EVENT_X(raw);
    e.y = (int)DX2_EVENT_Y(raw);
    return e;
}

static inline int dx2_point_in_rect(int px, int py, int x, int y, int w, int h) {
    return px >= x && py >= y && px < x + w && py < y + h;
}

#endif
