/* dx2_gfx.h - EXPERIMENTAL graphics wrapper.
 *
 * Every offset this calls through is UNVERIFIED for DX2 (see dx2_abi.h).
 * Build and confirm apps/probe FIRST. Only after check_probe.py reports
 * CONFIRMED should you risk installing anything that uses this header -
 * if the API table offsets are wrong, calling through a garbage function
 * pointer can hang or crash the watch, and you'd need your backup to
 * recover.
 *
 * Modeled on the framebuffer layout vtechvibes documented from a DX3
 * reference: four layer buffers, 128x128, 16-bit RGB555 pixels, a
 * {width,height,format,reserved,pixels} layer descriptor.
 */
#ifndef DX2_GFX_H
#define DX2_GFX_H

#include <stdint.h>
#include "dx2_abi.h"

#define DX2_SCREEN_W 128
#define DX2_SCREEN_H 128
#define DX2_FORMAT_RGB555 4

typedef struct {
    int16_t width, height, format, reserved;
    void *pixels;
} dx2_layer_t;

typedef void (*dx2_mem_setup_fn)(void);
typedef void *(*dx2_buffer_lookup_fn)(int index);
typedef void (*dx2_layer_setup_fn)(dx2_layer_t *layer, int16_t w, int16_t h, int16_t fmt, void *pixels);
typedef void (*dx2_layer_clear_fn)(dx2_layer_t *layer, uint16_t color);
typedef void (*dx2_gfx_mode_fn)(int mode);
typedef void *(*dx2_gfx_context_fn)(void);
typedef void (*dx2_present_fn)(dx2_layer_t *layer);
typedef void (*dx2_delay_fn)(int ms);

typedef struct {
    uint32_t base;
    dx2_mem_setup_fn mem_setup;
    dx2_buffer_lookup_fn buffer_lookup;
    dx2_layer_setup_fn layer_setup;
    dx2_layer_clear_fn layer_clear;
    dx2_gfx_mode_fn gfx_mode;
    dx2_gfx_context_fn gfx_context;
    dx2_present_fn present;
    dx2_delay_fn delay;
} dx2_gfx_t;

static inline void dx2_gfx_init(dx2_gfx_t *g, uint32_t load_address) {
    g->base = load_address;
    g->mem_setup = (dx2_mem_setup_fn)dx2_api(load_address, DX2_API_MEM_SETUP);
    g->buffer_lookup = (dx2_buffer_lookup_fn)dx2_api(load_address, DX2_API_BUFFER_LOOKUP);
    g->layer_setup = (dx2_layer_setup_fn)dx2_api(load_address, DX2_API_LAYER_SETUP);
    g->layer_clear = (dx2_layer_clear_fn)dx2_api(load_address, DX2_API_LAYER_CLEAR);
    g->gfx_mode = (dx2_gfx_mode_fn)dx2_api(load_address, DX2_API_GFX_MODE);
    g->gfx_context = (dx2_gfx_context_fn)dx2_api(load_address, DX2_API_GFX_CONTEXT);
    g->present = (dx2_present_fn)dx2_api(load_address, DX2_API_PRESENT);
    g->delay = (dx2_delay_fn)dx2_api(load_address, DX2_API_DELAY);
}

/* RGB555: bit15 unused/transparency flag per vtechvibes' notes, 5 bits each channel */
static inline uint16_t dx2_rgb555(uint8_t r, uint8_t g, uint8_t b) {
    return (uint16_t)(((r & 0x1F) << 10) | ((g & 0x1F) << 5) | (b & 0x1F));
}

/* Software-draw a filled rectangle directly into a layer's pixel buffer.
 * This does not call any unverified API - it's plain memory writes to a
 * buffer pointer the layer_setup call gave us, so if that pointer is
 * wrong this is where a crash would come from, not here. */
static inline void dx2_fill_rect(dx2_layer_t *layer, int x, int y, int w, int h, uint16_t color) {
    if (!layer->pixels) return;
    uint16_t *px = (uint16_t *)layer->pixels;
    int lw = layer->width, lh = layer->height;
    int x1 = x < 0 ? 0 : x, y1 = y < 0 ? 0 : y;
    int x2 = x + w > lw ? lw : x + w, y2 = y + h > lh ? lh : y + h;
    for (int yy = y1; yy < y2; yy++) {
        for (int xx = x1; xx < x2; xx++) {
            px[yy * lw + xx] = color;
        }
    }
}

#endif
