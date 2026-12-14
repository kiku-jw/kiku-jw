# KikuAI project reel

[Watch on YouTube](https://youtu.be/FV_Dt9OSA6o) · [Download the MP4](./KikuAI.mp4) · [Edit the scene settings](./project.json)

15 seconds · 1920 × 864 · 60 fps · stereo

## Cut the existing video

Download the whole `video/` folder. Import [KikuAI.otio](./KikuAI.otio) in an editor with OpenTimelineIO support. Keep [KikuAI.mp4](./KikuAI.mp4) and [Tracks/](./Tracks/) next to the timeline. Relink these files if the editor asks for media.

The video track has seven cuts. The titles and 3D objects are baked into the frames. To change them, use the source project below.

### Edit the soundtrack

All five stereo WAVs start at frame zero and run for 15 seconds at 48 kHz, 24 bit. Leave the faders at 0 dB to reproduce [Mix.wav](./Mix.wav). If you import the files manually, mute the MP4 audio before adding these tracks.

| Track | Contents |
| --- | --- |
| [Drums](./Tracks/Drums.wav) | Drum kit, shaker and handclaps |
| [Bass](./Tracks/Bass.wav) | Electric bass |
| [Guitar](./Tracks/Guitar.wav) | Chords, muted strokes and lead |
| [Piano](./Tracks/Piano.wav) | Chords and upper melody |
| [Foley](./Tracks/Foley.wav) | Cards, heartbeat, mouse, keyboard and camera |

To change notes or move a sound, edit [score.py](./src/score.py). The music runs at 102.4 BPM. At the default scene lengths, each app occupies one four-beat bar. The first downbeat lands at 1.40625 seconds. The effects use seconds from the start of the original cut and follow the apps when you change their order or duration. The music stays on its own grid.

Run `./reel remix` to hear your edits with the original picture. This copies the video stream without re-encoding it.

## Change text, timing or colors

Edit [project.json](./project.json) in a copy of this folder. Move complete objects in `scenes` to reorder the apps. Keep each `id` once so the artwork and sound cues follow the right app.

| Field | What it changes |
| --- | --- |
| `brand` | Opening and closing titles |
| `title`, `title_size`, `subtitle`, `platform` | Main copy and type size. Use `\n` for a second title line. |
| `weight` | Relative screen time. Change one scene from 5 to 6 and another from 5 to 4 to transfer about 0.47 seconds. The reel stays 15 seconds long. |
| `palette` | Three six-digit hex colors for background light and reflections |
| `question`, `metrics`, `gallery`, `items`, `script` | Text on the objects in each scene |
| `audio` | Relative music, drum and effect levels. Set one to 0 to mute it. `gain_db` trims the master and all five tracks. |

## Render on macOS

Tested on Apple silicon with Metal, Apple command line tools, [uv](https://docs.astral.sh/uv/) and FFmpeg with VideoToolbox, libsvtav1 and libwebp. The first run sets up Python 3.12 and the pinned dependencies in `.venv`.

From the repository root, run the following commands.

```sh
cd video
./reel preview
open build/preview.jpg
```

Check the title lengths and text on the objects. Then run the commands you need.

| Command | Output in `build/` |
| --- | --- |
| `./reel render` | New picture and soundtrack, with the same files as `remix` plus silent `picture.mp4` |
| `./reel audio` | Stereo `soundtrack.wav` and five WAVs in `Tracks/` |
| `./reel remix` | All audio outputs plus `KikuAI.mp4` and `KikuAI.otio` using the existing picture |
| `./reel banner` | 60 fps AVIF, 20 fps WebP fallback and JPEG still from the most recent render |

Each run replaces its own outputs in `build/`. The original movie, timeline, profile and YouTube upload stay unchanged. To refresh the profile, review all three banner files and copy them to [assets](../assets/). Update the YouTube link in the [profile README](../README.md) if the movie URL changes.

## Source files

- [film.py](./src/film.py) controls the 3D motion, camera and type. [project.py](./src/project.py) maps relative scene lengths to the animation and sound cues.
- [paint.py](./src/paint.py) draws the textures from [the logo and app icons](./art/). The FitKiku heart and KikuAI petals use the original icon shapes.
- [render.mm](./src/render.mm) and [shader.metal](./src/shader.metal) handle rendering, materials and lighting.
- [score.py](./src/score.py) arranges the samples. [studio.py](./src/studio.py) plays them and [mix.py](./src/mix.py) mixes the tracks. [timeline.py](./src/timeline.py) exports the cuts.

[Inter](./fonts/OFL-inter.txt) and [Inter Tight](./fonts/OFL-intertight.txt) are bundled under their SIL Open Font Licenses. Menlo comes from macOS. The [repository license](../LICENSE) covers the profile materials.

## Sample credits

The [sample folder](./samples/) includes trimmed 44.1 kHz mono clips, plus neighboring pitches for edits. [sources.json](./samples/sources.json) lists the source for each WAV. The source recordings use [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

- Karoryfer Samples · [Big Rusty Drums](https://github.com/sfzinstruments/karoryfer.big-rusty-drums), [Fashion Bass](https://github.com/sfzinstruments/karoryfer.fashionbass), [Shinyguitar](https://github.com/sfzinstruments/karoryfer.shinyguitar)
- Versilian Studios · [Community Sample Library](https://github.com/sgossner/VCSL)
- Kenney · [Casino Audio](https://opengameart.org/content/54-casino-sound-effects-cards-dice-chips), [UI SFX](https://opengameart.org/content/51-ui-sound-effects-buttons-switches-and-clicks)
- Unicae Games · [Keyboard Soundpack 1](https://opengameart.org/content/keyboard-soundpack-1-typing-and-single-keystrokes)
