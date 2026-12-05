// SPDX-FileCopyrightText: Copyright 2024 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <array>

#include "common/types.h"

namespace Shader {

struct Profile {
    u32 max_viewport_width{};
    u32 max_viewport_height{};
    u32 max_shared_memory_size{};
    u32 supported_spirv{0x00010000};
    u32 subgroup_size{};
    u32 sparse_page_shift{};
    u32 uniform_buffer_max_range{};
    u32 uniform_buffer_alignment{};
    u32 uniform_buffer_slots{};
    u8 uniform_buffer_level{};
    bool support_int8{};
    bool support_int16{};
    bool support_int64{};
    bool support_float16{};
    bool support_float64{};
    bool supports_denorm_behavior_independence{};
    bool supports_rounding_mode_independence{};
    bool support_fp16_denorm_preserve{};
    bool support_fp16_denorm_flush{};
    bool support_fp16_round_to_zero{};
    bool support_fp32_denorm_preserve{};
    bool support_fp32_denorm_flush{};
    bool support_fp32_round_to_zero{};
    bool support_fp64_denorm_preserve{};
    bool support_fp64_denorm_flush{};
    bool support_fp64_round_to_zero{};
    bool support_fp16_signed_zero_inf_nan_preserve{};
    bool support_fp32_signed_zero_inf_nan_preserve{};
    bool support_fp64_signed_zero_inf_nan_preserve{};
    bool supports_image_load_store_lod{};
    bool supports_native_cube_calc{};
    bool supports_trinary_minmax{};
    bool supports_buffer_fp32_atomic_min_max{};
    bool supports_image_fp32_atomic_min_max{};
    bool supports_buffer_int64_atomics{};
    bool supports_shared_int64_atomics{};
    bool supports_workgroup_explicit_memory_layout{};
    bool supports_amd_shader_explicit_vertex_parameter{};
    bool supports_fragment_shader_barycentric{};
    bool supports_shader_subgroup_clock{};
    bool has_broken_spirv_clamp{};
    bool lower_left_origin_mode{};
    bool needs_manual_interpolation{};
    /// gow3: NVIDIA without fragment shader barycentrics (Pascal and older).
    bool needs_integer_interpolation_fix{};
    bool needs_lds_barriers{};
    bool needs_buffer_offsets{};
    bool needs_unorm_fixup{};
    bool needs_clip_distance_emulation{};
    bool supports_shader_stencil_export{};

    // Stable across runs and compiler padding. The profile itself is still
    // checked after opening a cache to guard against a fingerprint collision.
    auto CacheKeyFields() const {
        return std::array{
            u32(uniform_buffer_level),
            max_viewport_width,
            max_viewport_height,
            max_shared_memory_size,
            supported_spirv,
            subgroup_size,
            sparse_page_shift,
            uniform_buffer_max_range,
            uniform_buffer_alignment,
            uniform_buffer_slots,
            u32(support_int8),
            u32(support_int16),
            u32(support_int64),
            u32(support_float16),
            u32(support_float64),
            u32(supports_denorm_behavior_independence),
            u32(supports_rounding_mode_independence),
            u32(support_fp16_denorm_preserve),
            u32(support_fp16_denorm_flush),
            u32(support_fp16_round_to_zero),
            u32(support_fp32_denorm_preserve),
            u32(support_fp32_denorm_flush),
            u32(support_fp32_round_to_zero),
            u32(support_fp64_denorm_preserve),
            u32(support_fp64_denorm_flush),
            u32(support_fp64_round_to_zero),
            u32(support_fp16_signed_zero_inf_nan_preserve),
            u32(support_fp32_signed_zero_inf_nan_preserve),
            u32(support_fp64_signed_zero_inf_nan_preserve),
            u32(supports_image_load_store_lod),
            u32(supports_native_cube_calc),
            u32(supports_trinary_minmax),
            u32(supports_buffer_fp32_atomic_min_max),
            u32(supports_image_fp32_atomic_min_max),
            u32(supports_buffer_int64_atomics),
            u32(supports_shared_int64_atomics),
            u32(supports_workgroup_explicit_memory_layout),
            u32(supports_amd_shader_explicit_vertex_parameter),
            u32(supports_fragment_shader_barycentric),
            u32(supports_shader_subgroup_clock),
            u32(has_broken_spirv_clamp),
            u32(lower_left_origin_mode),
            u32(needs_manual_interpolation),
            u32(needs_integer_interpolation_fix),
            u32(needs_lds_barriers),
            u32(needs_buffer_offsets),
            u32(needs_unorm_fixup),
            u32(needs_clip_distance_emulation),
            u32(supports_shader_stencil_export),
        };
    }

    bool operator==(const Profile&) const = default;
};

} // namespace Shader
