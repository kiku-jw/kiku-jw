"""Build a portable, frame-accurate OTIO cut list next to its MP4."""

import sys
from pathlib import Path

import opentimelineio as otio

from project import BRAND, FPS, SECONDS, cuts


def span(start, stop):
    return otio.opentime.TimeRange(
        otio.opentime.RationalTime(start, FPS),
        otio.opentime.RationalTime(stop - start, FPS),
    )


def write(mp4):
    timeline = otio.schema.Timeline(name=BRAND["title"])
    for kind in ("Video", "Audio"):
        track = otio.schema.Track(name=kind, kind=kind)
        timeline.tracks.append(track)
        clips = cuts() if kind == "Video" else [("Soundtrack", 0, FPS * SECONDS)]
        for title, start, stop in clips:
            media = otio.schema.ExternalReference(
                target_url=mp4.name, available_range=span(0, FPS * SECONDS)
            )
            track.append(
                otio.schema.Clip(name=title, source_range=span(start, stop), media_reference=media)
            )
    path = mp4.with_suffix(".otio")
    otio.adapters.write_to_file(timeline, str(path))
    check = otio.adapters.read_from_file(str(path))
    assert [len(t) for t in check.tracks] == [7, 1]
    for track in check.tracks:
        assert track.duration().to_frames() == FPS * SECONDS
        for clip in track:
            assert clip.range_in_parent() == clip.source_range
            assert (path.parent / clip.media_reference.target_url).is_file()
    print(path, "— 7 scenes, 1 soundtrack, 900 frames")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
