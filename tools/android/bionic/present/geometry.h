#pragma once
#include <stdint.h>

static inline void gow3_display_size(int w, int h, uint32_t width, uint32_t height,
                                    int fullscreen, int* dw, int* dh) {
    *dw = w;
    *dh = h;
    if (fullscreen) return;
    *dh = (int)((int64_t)w * height / (width ? width : 1));
    if (*dh > h) { *dh = h; *dw = (int)((int64_t)h * width / (height ? height : 1)); }
}

/* The properties persisted on one SurfaceControl. Zero-initialize when it is replaced. */
typedef struct {
    int window_width, window_height;
    uint32_t buffer_width, buffer_height;
    int fullscreen;
    int valid;
} Gow3PresentGeometry;

static inline int gow3_geometry_matches(const Gow3PresentGeometry* previous,
                                        const Gow3PresentGeometry* next) {
    return previous->valid &&
           previous->window_width == next->window_width &&
           previous->window_height == next->window_height &&
           previous->buffer_width == next->buffer_width &&
           previous->buffer_height == next->buffer_height &&
           previous->fullscreen == next->fullscreen;
}
