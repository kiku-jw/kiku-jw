# KikuAI project reel

[Watch on YouTube](https://youtu.be/uTSpxhf38k8) · [Download the original MP4](./KikuAI.mp4) · [Edit the scene settings](./project.json)

15 seconds · 1920 × 864 · 60 fps · stereo

## Cut the existing video

Keep [KikuAI.otio](./KikuAI.otio) and [KikuAI.mp4](./KikuAI.mp4) together. Import the OpenTimelineIO file in an editor with OTIO support. If the editor asks for media, relink the adjacent MP4.

The video track has seven cuts, from the opening logo through five apps to the closing logo. The audio track uses the full mix from the same MP4. The text and 3D objects are baked into these clips. To change them, use the source project below.

## Change text, timing or colors

Edit [project.json](./project.json) in a copy of this folder. Move complete objects in `scenes` to reorder the apps. Keep each `id` once so the artwork and sound cues follow the right app.

| Field | What it changes |
| --- | --- |
| `brand` | Opening and closing titles |
| `title`, `title_size`, `subtitle`, `platform` | Main copy and type size. Use `\n` for a second title line. |
| `weight` | Relative screen time. Change one scene from 5 to 6 and another from 5 to 4 to transfer one beat, about 0.47 seconds. The reel stays 15 seconds long. |
| `palette` | Three six-digit hex colors for background light and reflections |
| `question`, `metrics`, `gallery`, `items`, `script` | Text on the objects in each scene |
| `audio` | Relative music, drum and effect levels. Set one to 0 to mute it. `gain_db` controls the final MP4 volume. |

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
| `./reel render` | New `KikuAI.mp4`, matching `KikuAI.otio`, silent `picture.mp4` and stereo `soundtrack.wav` |
| `./reel audio` | Just the WAV mix, before the final MP4 gain |
| `./reel banner` | 60 fps AVIF, 20 fps WebP fallback and JPEG still from the most recent render |

Each run replaces its own outputs in `build/`. The original movie, timeline, profile and YouTube upload stay unchanged. To refresh the profile, review all three banner files and copy them to [assets](../assets/). Update the YouTube link in the [profile README](../README.md) if the movie URL changes.

## Source files

- [film.py](./src/film.py) controls the 3D motion, camera and type. [project.py](./src/project.py) maps scene durations to the 32-beat score.
- [paint.py](./src/paint.py) draws the textures from [the logo and app icons](./art/). The FitKiku heart and KikuAI petals use the original icon shapes.
- [render.mm](./src/render.mm) and [shader.metal](./src/shader.metal) handle rendering, materials and lighting.
- [score.py](./src/score.py) synthesizes the music and sound effects. [timeline.py](./src/timeline.py) exports the cuts.

[Inter](./fonts/OFL-inter.txt) and [Inter Tight](./fonts/OFL-intertight.txt) are bundled under their SIL Open Font Licenses. Menlo comes from macOS. The [repository license](../LICENSE) covers the profile materials.
