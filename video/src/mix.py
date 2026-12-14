"""Print the five shared-fader stems. All tracks start at picture zero."""

from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import maximum_filter1d, uniform_filter1d

from project import AUDIO, TRACKS
from studio import SR, eq, n, room, wav


def read(part):
    return sf.read("dry-" + part + ".wav")[0]


def sat(x, drive):
    return np.tanh(x * drive) / drive


def smooth(x, dur):
    return uniform_filter1d(x, n(dur), axis=0, mode="nearest")


def delay(x, dt):
    return np.pad(x[: -n(dt)], [(n(dt), 0), (0, 0)])


def tone(x, hpf, lpf, hot, warm, fizz):
    x = eq(x, hpf, lpf)
    x = sat(x + eq(x, hi=197) * warm + eq(x, lo=3200) * fizz, hot)
    return x


def glue(x, thresh, amt):
    power = smooth(np.mean(x * x, axis=1), 0.037)
    envelope = maximum_filter1d(power, n(0.025), mode="nearest")
    return smooth(np.minimum(1, (thresh**2 / np.maximum(1e-9, envelope)) ** (amt * 0.5)), 0.059)[
        :, None
    ]


def width(x, multiplier):
    mid = x.mean(axis=1, keepdims=True)
    return mid + (x - mid) * multiplier


def weight(x, gain):
    # A little space for the fundamental under the bass guitar.
    eq = signal.butter(2, [30, 80], btype="bandpass", fs=SR, output="sos")
    return x + gain * signal.sosfiltfilt(eq, x, axis=0)


def melody(part):
    m = tone(read(part), 162, 7100, 2.67, 0.04, 0.041) * 1.06
    m = (
        m
        + delay(eq(m, 300, 3800), 0.216)[:, ::-1] * [0.143, 0.089]
        + delay(eq(m, 401, 4110), 0.429) * [0.03, 0.09]
    )
    return m + 0.29 * room(m, 1.06)


def print_mix(drive=1.98):
    k = tone(read("drums"), 29, 14000, 1.86, 0.086, 0.023)
    a = tone(read("air"), 415, 15900, 2.6, 0, 0.039) * 0.83
    kit = k * 0.913 + a + 0.213 * room(k + 0.85 * a, 0.46)
    kit = weight(width(kit, 1.16), 0.41)
    kit *= glue(kit, 0.131, 0.24)
    b = read("bass")
    b = b + signal.sosfiltfilt(signal.butter(2, 131, fs=SR, output="sos"), b, axis=0) * 0.508
    b = tone(b, 32, 2900, 2.88, 0.12, 0.014) * 0.95
    b = weight(b, 0.32)
    b *= glue(b, 0.105, 0.40)
    g = tone(read("guitar"), 150, 7100, 2.23, 0.04, 0.055) * 0.91
    g += delay(eq(g, 286, 4550), 0.022)[:, ::-1] * [0.26, 0.09]
    guitar = g + 0.225 * room(g, 0.49) + melody("lead")
    p = tone(read("keys"), 91, 7300, 2.2, 0.0, 0.13) * 1.09
    piano = p + 0.32 * room(p, 1.28) + melody("top")
    f = tone(read("fx"), 53, 14700, 2.39, 0.0, 0.085)
    fx = (f + 0.19 * room(f, 0.35)) * 0.914
    stems = {
        "Drums": kit,
        "Bass": b,
        "Guitar": width(guitar, 1.38),
        "Piano": width(piano, 1.45),
        "Foley": width(fx, 1.1),
    }
    assert tuple(stems) == TRACKS
    for label, stem in stems.items():
        group = {"Foley": "effects", "Drums": "drums"}.get(label, "music")
        stem *= AUDIO[group]
    x = sum(stems.values())
    gain = glue(x, 0.139, 0.29) * drive
    y = np.abs(x) * gain
    # Mix-bus curve with a linear middle. Keep the transform common to the stems.
    knee = 0.513
    ceiling = 0.821
    gain = gain * np.minimum(
        1.0,
        (knee + (ceiling - knee) * np.tanh(np.maximum(0, y - knee) / (ceiling - knee)))
        / np.maximum(y, 0.0001),
    )
    gain[: n(0.004)] *= np.linspace(0, 1, n(0.004))[:, None] ** 0.6
    gain[-n(0.288) :] *= np.sin(np.linspace(np.pi / 2, 0, n(0.288)))[:, None] ** 2
    gain *= 10 ** (AUDIO["gain_db"] / 20)
    # Preserve the balance and stem sum even with all the level controls turned up.
    peak = max(np.max(np.abs(a * gain)) for a in stems.values())
    if peak > 0.975:
        gain *= 0.975 / peak
    path = Path("print")
    path.mkdir(exist_ok=True)
    for label, a in stems.items():
        v = a * gain
        print(
            label,
            "peak",
            round(abs(v).max(), 3),
            "rms",
            round(10 * np.log10(max(1e-15, np.mean(v * v))), 2),
        )
        wav(path / (label + ".wav"), v)
    wav("master-44100.wav", x * gain)
    print("mix pk/rms", abs(x * gain).max(), 10 * np.log10(max(1e-15, np.mean((x * gain) ** 2))))


if __name__ == "__main__":
    print_mix()
