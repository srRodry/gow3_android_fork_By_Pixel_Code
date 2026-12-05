package ro.cobrabm.fexdroid;

import java.io.IOException;
import java.nio.file.Files;

public final class EdgeProfileStatusTest {
    public static void main(String[] args) throws IOException {
        var log = Files.createTempFile("edge-profile", ".log");
        var token = "9740568c-c1fa-4ace-8150-408e19fae019";
        var applied = "PIXEL_EDGE30 profile=" + token + " patch720p=applied target=30\n";
        var video = "VideoOut: vblank 60 Hz, frame limit 30 FPS\n";
        try {
            check(!EdgeProfileStatus.confirmed(log.toFile(), token));
            Files.writeString(log, applied);
            check(!EdgeProfileStatus.confirmed(log.toFile(), token));
            Files.writeString(log, applied.replace("applied", "unconfirmed") + video);
            check(!EdgeProfileStatus.confirmed(log.toFile(), token));
            Files.writeString(log, applied + video.replace("limit 30", "limit 60"));
            check(!EdgeProfileStatus.confirmed(log.toFile(), token));
            Files.writeString(log, applied + video);
            check(!EdgeProfileStatus.confirmed(log.toFile(), "other-launch-profile"));
            check(EdgeProfileStatus.confirmed(log.toFile(), token));

            // Lean profile: one line carries both runtime facts.
            var leanApplied = "PIXEL_LEAN profile=" + token + " render360p=applied shadows=off\n";
            check(!EdgeProfileStatus.leanConfirmed(log.toFile(), token));
            Files.writeString(log, leanApplied.replace("render360p=applied", "render360p=unconfirmed"));
            check(!EdgeProfileStatus.leanConfirmed(log.toFile(), token));
            Files.writeString(log, leanApplied.replace("shadows=off", "shadows=on"));
            check(!EdgeProfileStatus.leanConfirmed(log.toFile(), token));
            Files.writeString(log, leanApplied);
            check(!EdgeProfileStatus.leanConfirmed(log.toFile(), "other-launch-profile"));
            check(EdgeProfileStatus.leanConfirmed(log.toFile(), token));
        } finally {
            Files.delete(log);
        }
    }
    private static void check(boolean condition) {
        if (!condition) throw new AssertionError("Incorrect profile confirmation");
    }
}
