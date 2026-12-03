package com.gow3.android.data

/** Opt-in starting point for the Edge 30 Ultra; deliberately leaves the driver and save data alone. */
internal object Edge30Profile {
    val settings: Map<String, String> = mapOf(
        "render_resolution" to "720p",
        "engine_fps" to "60",
        "fps_limit" to "30",
        "vsync" to "1",
        "frames_queued" to "2",
    )

    fun matches(ini: Map<String, String>): Boolean = settings.all { (key, value) -> ini[key] == value }
}
