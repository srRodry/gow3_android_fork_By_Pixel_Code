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

/* Surface geometry belongs to the child layer, not the current buffer.
 * Access is serialized by the presenter's lock; zero-init for a new layer. */
typedef struct {
    int valid, window_w, window_h, fullscreen;
    uint32_t buffer_w, buffer_h;
} Gow3SurfaceGeometry;

static inline int gow3_surface_geometry_changed(const Gow3SurfaceGeometry* cached,
                                                int window_w, int window_h,
                                                uint32_t buffer_w, uint32_t buffer_h, int fullscreen) {
    return !cached->valid || cached->window_w != window_w || cached->window_h != window_h ||
           cached->buffer_w != buffer_w || cached->buffer_h != buffer_h ||
           cached->fullscreen != fullscreen;
}
