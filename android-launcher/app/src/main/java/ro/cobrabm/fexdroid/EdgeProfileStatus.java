package ro.cobrabm.fexdroid;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.IOException;

/** Confirm the saved profile against this launch, never just the menu values. */
public final class EdgeProfileStatus {
    public static boolean confirmed(File log, String token) {
        if (token == null || !log.isFile()) return false;
        try (BufferedReader reader = new BufferedReader(new FileReader(log))) {
            return confirmed(reader, token);
        } catch (IOException ignored) {
            return false;
        }
    }

    static boolean confirmed(BufferedReader reader, String token) throws IOException {
        boolean patch = false, video = false;
        for (int i = 0; i < 512; i++) {
            String line = reader.readLine();
            if (line == null) break;
            if (line.equals("PIXEL_EDGE30 profile=" + token + " patch720p=applied target=30")) patch = true;
            if (line.matches("VideoOut: vblank [0-9]+ Hz, frame limit 30 FPS")) video = true;
            if (patch && video) return true;
        }
        return false;
    }

    private EdgeProfileStatus() {}
}
