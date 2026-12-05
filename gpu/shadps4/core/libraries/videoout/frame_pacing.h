// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <cstdint>

namespace Libraries::VideoOut {

constexpr std::uint32_t FlipVblankInterval(std::uint32_t vblank_hz, std::uint32_t fps) {
    return fps && vblank_hz % fps == 0 ? vblank_hz / fps : 0;
}

constexpr bool CountedFlipSlot(std::uint32_t interval, bool already_flipped,
                               std::uint64_t last_vblank, std::uint64_t vblank) {
    return !already_flipped || vblank - last_vblank >= interval;
}

} // namespace Libraries::VideoOut
