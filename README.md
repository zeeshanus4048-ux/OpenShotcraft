# OpenShotcraft

A small, renderer-independent planning toolkit for intentional documentary
animation. Define what each shot should communicate, specify two camera poses,
then compile a reproducible frame-by-frame plan for Blender or other renderers.
Check the delivery file against that plan before reviewing picture and sound.

## Why this exists

Camera moves often get improvised during rendering, and a missing frame or
unexpected frame rate can be hard to catch in long animated explainers.
OpenShotcraft makes camera timing explicit and separates technical preflight
from creative approval. It does not generate scenes, assets, or narration.

## Quick start

Requires Python 3.10+; no Python dependencies. FFmpeg (ffprobe) is optional
for media checks; Blender is optional for importing a camera plan.

```sh
python -m openshotcraft validate examples/reveal.json
python -m openshotcraft compile examples/reveal.json compiled.json
python -m openshotcraft qc your-video.mp4 --plan examples/reveal.json
python -m unittest discover -s tests -v
```

Optional: `python -m pip install -e .` adds the openshotcraft command.

### Use a plan in Blender

```sh
blender -b your-scene.blend -P blender/import_camera.py -- compiled.json directed.blend
```

Open directed.blend in Blender. There are individual shot cameras in a new
collection, camera-bound timeline markers, and baked pose and focal-length
keys on every frame. Existing assets are unchanged; the output must be a new
file. Use a source scene without existing camera-bound markers.

The example assumes an object centred near (0, 0, 1) in a Z-up scene, measured
in Blender units. Add your own geometry, environment, lighting and materials.
Review framing and occlusion before rendering. The importer assumes a 36 mm
horizontal sensor; roll is chosen by Blender's look-at rotation. Near-vertical
views may require a different up-vector convention. Sampled keyframes are
intended for frame playback; subframe motion is not certified.

## Plan format (version 1)

- **fps**: integer frames per second, 1–120.
- **resolution**: [width,height] in pixels.
- **shots**: ordered list. Each shot has a unique id, frames (at least 2),
  subject, purpose, start, end and optional ease.
- **start/end**: position and target are each three finite coordinates;
  lens_mm is a focal length in millimetres from 8 to 300.
- **ease**: linear, smoothstep or smootherstep (default). The last frame
  reaches the final pose. The next shot begins on the next frame; no duplicate
  timeline frames, implicit pauses or invented dissolves.

Shot lengths are integer frames, not floating-point seconds. To hold a static
shot, set start and end to the same pose. Plans are capped at 100,000 frames to
avoid runaway compilation. This version supports straight interpolated paths
and hard cuts, not collision avoidance, spline paths or rack focus.

## Media preflight

The QC command reads a local file with ffprobe, counts decoded video frames,
reports dimensions, average FPS, codec, audio stream count and duration, and
compares frame count, FPS and dimensions with a plan. Mismatches exit 1;
invalid input or tool failure exits 2. No audio is a warning, not a failure
(silent proofs are useful).

A pass does not certify constant frame timing, motion blur, sound quality,
colour, factual accuracy or viewer retention. Always inspect actual playback.

## Contribution ideas

- Camera splines and collision checks with original demo scenes.
- Explicit safe-area overlays and shot-by-shot timing diagnostics.
- Exporters for other renderers and NLEs.
- Cross-platform test cases, especially Blender versions and frame rates.

Open an issue with a small reproducible example. Do not share private project
files, personal data or credentials. See CONTRIBUTING.md. MIT licensed.
