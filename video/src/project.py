"""The animation uses 32 units at 128 BPM. Five units equal one bar of the score."""

import json
import math
import re
from pathlib import Path

FPS = 60
SECONDS = 15
BEATS = 32
IDS = ("say-more", "fitkiku", "downloader", "clipstash", "kyuva")
ROOT = Path(__file__).resolve().parents[1]
PROJECT = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
TRACKS = ("Drums", "Bass", "Guitar", "Piano", "Foley")
BRAND = PROJECT["brand"]
SCENES = PROJECT["scenes"]
BY_ID = {s["id"]: s for s in SCENES}
AUDIO = PROJECT["audio"]


def require(ok, message):
    if not ok:
        raise ValueError("project.json — " + message)


require(
    len(SCENES) == len(IDS) and set(BY_ID) == set(IDS),
    "include each of the five scene IDs exactly once",
)
for item in [BRAND, *SCENES]:
    require(
        len(item["palette"]) == 3
        and all(re.fullmatch("[0-9A-Fa-f]{6}", c) for c in item["palette"]),
        "each palette needs three six-digit hex colors",
    )
    require(
        item["title"].strip() and item["subtitle"].strip(), "titles and subtitles cannot be empty"
    )
for item in SCENES:
    require(math.isfinite(item["weight"]) and item["weight"] > 0, "weights must be positive")
    require(
        len(item["title"].split("\n")) <= 2 and 0 < item["title_size"] <= 240,
        "use one or two title lines and title_size between 1 and 240",
    )
for name, field in [("say-more", "question"), ("clipstash", "items"), ("kyuva", "script")]:
    require(len(BY_ID[name][field]) == 3, field + " needs three lines")
metrics = BY_ID["fitkiku"]["metrics"]
require(len(metrics) == 2 and all(len(m) == 2 for m in metrics), "use two metric pairs")
for key in ["music", "drums", "effects"]:
    require(0 <= AUDIO[key] <= 2, "audio levels must be between 0 and 2")
require(-96 <= AUDIO["gain_db"] <= 0, "gain_db must be between -96 and 0")


# Relative weights share the 25 beats between the logo animations.
def timings():
    total = sum(s["weight"] for s in SCENES)
    start = 3.0
    table = {}
    for s in SCENES:
        length = 25 * s["weight"] / total
        table[s["id"]] = (start, length)
        start += length
    return table


SPANS = timings()


def locate(b):
    """Return the scene index and its internal five-beat animation clock."""
    if b < 3 or b >= 28:
        return len(IDS), b - 32 if b >= 28 else b
    for name, (start, duration) in reversed(SPANS.items()):
        if b >= start:
            return IDS.index(name), (b - start) * (5 / duration)


def effect_time(seconds):
    """Attach the sound cues to the project that moves with them."""
    unit = SECONDS / BEATS
    original = seconds / unit
    # The card fan starts just before the picture cuts to Say More!
    if not 2.95 <= original < 28:
        return seconds
    idx = max(0, int((original - 3) // 5))
    start, duration = SPANS[IDS[idx]]
    return (start + (original - 3 - 5 * idx) * (duration / 5)) * unit


def cuts():
    titles = ["Opening", *[s["title"].replace("\n", " ") for s in SCENES], "Closing"]
    beats = [0, *[span[0] for span in SPANS.values()], 28, BEATS]
    frames = [math.ceil(b * FPS * SECONDS / BEATS) for b in beats]
    return list(zip(titles, frames, frames[1:]))
