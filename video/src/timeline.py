"""Build a portable, frame-accurate OTIO cut list next to its MP4."""

import sys
from pathlib import Path

import opentimelineio as otio
import soundfile as sf

from project import BRAND, FPS, SECONDS, TRACKS, cuts


def span(start, stop):
    return otio.opentime.TimeRange(
        otio.opentime.RationalTime(start, FPS),
        otio.opentime.RationalTime(stop - start, FPS),
    )


def write(mp4):
    timeline = otio.schema.Timeline(name=BRAND["title"])
    full = span(0, FPS * SECONDS)
    video = otio.schema.Track(name="Video", kind=otio.schema.TrackKind.Video)
    timeline.tracks.append(video)
    for title, start, stop in cuts():
        media = otio.schema.ExternalReference(target_url=mp4.name, available_range=full)
        video.append(
            otio.schema.Clip(name=title, source_range=span(start, stop), media_reference=media)
        )
    for label in TRACKS:
        url = "Tracks/" + label + ".wav"
        info = sf.info(mp4.parent / url)
        if (info.frames, info.samplerate, info.channels) != (SECONDS * 48000, 48000, 2):
            raise ValueError(f"Unexpected audio format or duration in {url}")
        track = otio.schema.Track(name=label, kind=otio.schema.TrackKind.Audio)
        media = otio.schema.ExternalReference(target_url=url, available_range=full)
        track.append(otio.schema.Clip(name=label, source_range=full, media_reference=media))
        timeline.tracks.append(track)
    path = mp4.with_suffix(".otio")
    otio.adapters.write_to_file(timeline, str(path))
    check = otio.adapters.read_from_file(str(path))
    assert [len(t) for t in check.tracks] == [7] + [1] * len(TRACKS)
    for track in check.tracks:
        assert track.duration().to_frames() == FPS * SECONDS
        for clip in track:
            assert clip.range_in_parent() == clip.source_range
            assert (path.parent / clip.media_reference.target_url).is_file()
    print(path, "— 7 scenes, 5 audio tracks, 900 frames")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
