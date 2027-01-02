# Pairview

Pairview takes two timestamped RGB streams and turns them into one silent, reviewable movie. The player sees the whole task. The inset shows the robot's actual camera at that simulation tick. The editor checks the two clocks before it encodes anything.

## Try the five-second example

Run from this directory with Python 3.12 and the DejaVu fonts installed. The checker itself uses only the standard library. The calibration example draws two test patterns with independent sizes.

```sh
python -m pip install -r requirements.txt
python -S -m unittest test_pairview
python example.py demo
python -S -m pairview check demo/trial.json demo/player.jsonl demo/robot.jsonl
python -m pairview compose demo/trial.json demo/player.jsonl demo/robot.jsonl demo/out
python -m pairview encode demo/out --mb 3 --preset fast
python -m pairview inspect demo/out
```

Use an empty destination for each example or recording. The output includes `film.mp4`, a 24-frame contact sheet, a second sheet at every grasp and at ten-second intervals, machine-readable indexes and `audit.json`. Each tile gives both the movie time and simulation time. The test patterns are for the tool only.

## Bring two frame directories

Start a manifest from `example.py`. Use a separate source for the trial identity and event times, such as a trace written by the simulator. For example, a 500-tick run at 100 Hz with 20 Hz images has 101 paired pictures including both endpoints.

```json
{"version":1,"trial":"gate/win/7","goal":"Open the gate","plan":"win","seed":7,
 "player":"hall","robot":"wrist","hz":100,"fps":20,"end":500,"limit":600,
 "canvas":[1280,720],"fast":4,"hold":40,"events":[{"name":"open","tick":400}]}
```

Write one JSON object per image into each track's JSONL. Paths are relative to the file for that track. Both tracks must start with frame zero and carry the same score and any optional points and phase. The field `rect` is the destination in pixels, in the order x, y, width, height. A 4:3 camera therefore stays 4:3 even inside a widescreen movie.

```json
{"trial":"gate/win/7","camera":"hall","frame":0,"tick":0,"width":1920,"height":1080,"image":"a/0.png","rect":[0,0,1280,720],"score":0}
{"trial":"gate/win/7","camera":"wrist","frame":0,"tick":0,"width":640,"height":480,"image":"b/0.png","rect":[940,460,320,240],"score":0}
```

The first object belongs in `player.jsonl` and the second in `robot.jsonl`. Use `timing.fit` to obtain an integer rectangle inside a larger slot. The main picture must fill the canvas. Include `sha256` for an encoded file or `rgb_sha256` for decoded RGB bytes. The compositor verifies these for the images it reads. The manifest clock must be divisible by the frame rate. End on the last tick even if that is a fraction of a frame.

## Integrate a simulator

The callback in `editor.edit` can avoid saving thousands of full-size pictures. Render both views of the same state at each requested `Cut`, use `editor.record` to stamp each image, and return the two RGB images followed by their two rows. The default layout displays the goal, clock, remaining time, score, plan, seed and speed. A custom HUD can use `frame.pair` and draw outside the inset. Match the phase suffix `• grip` to mark a grasp in the second contact sheet.

- `timing` checks trial ID, camera, frame order, timestamp, coverage, exact aspect ratio and destination bounds for both streams. The output tracks contain only selected frames. Check them again with `--selected`.
- `timeline` keeps the first three seconds, at least two seconds before each event, the following 0.6 seconds, and the end at normal speed. At the beginning of a trial it protects all available frames. Elsewhere it skips only complete intervals. `check_windows` independently checks the labels and protected intervals. The last picture can be held with the label END.
- `movie` writes a lossless RGB master, then uses a two-pass H.264 encode in YUV 4:2:0. The target size is approximate. Only the final MP4 needs to be published.
- `review` decodes every frame, checks rate, dimensions, length, score log and source tick, and compares 16 × 9 color summaries of both the whole picture and inset to the pre-encode images. A mean absolute channel error of 14 or more on either view flags a frame. This threshold is a diagnostic choice on the 0–255 scale.

Metadata checks can detect a swapped camera ID or one-frame delay. They cannot prove provenance when a producer lies about a pixel buffer or labels the wrong camera consistently. Small color summaries can also miss small moving objects. Inspect the output sheets, read the source trial and check the grip.

## Reuse and license

Copy `pairview/`, `example.py`, `test_pairview.py` and `requirements.txt` together. The editor needs no scene files, physics engine or credentials. The task-specific caller is separate. Original code by ZSHYC, released under Apache-2.0. Pillow and imageio-ffmpeg are external dependencies. The latter calls its FFmpeg executable with libx264. No encoder or fonts are distributed here.
