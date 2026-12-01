# 08 Editing modes

Status: complete.

## What it shows

Eight ways to change or steer a video with AI, one short example each. Seven of them run on LTX 2.3, Lightricks' video model, through fal. The eighth, mixing several reference pictures into one shot, is something LTX 2.3 can't do yet, so that one runs on Kling 4.0, with the LTX attempt kept next to it so the room can see why. Each mode has its own labelled before/after, and two overview videos put all eight in one place.

## The modes

| # | Mode | What it does | Endpoint | Prompt (shortened) | fal time (wall clock) | Comparison |
|---|---|---|---|---|---|---|
| 1 | Inpaint | Repaints only the part of a clip under a mask and leaves the rest alone. | `fal-ai/ltx-2.3-quality/inpaint` | Put a red coffee-cup sign where the store sign is | 154 s (289 s) | `01-inpaint/output/comparison.mp4` |
| 2 | Outpaint | Makes the frame bigger and invents what's past the original edges. | `fal-ai/ltx-2.3-quality/outpaint` | The same intersection seen wider, 16:9 to 21:9 | 60 s (148 s) | `02-outpaint/output/comparison.mp4` |
| 3 | Ingredients | Builds one new shot out of several reference pictures, here a character and a place. | `kling/v4/reference-to-video` (LTX 2.3 attempt shown next to it) | The keeper from @Image1 walks the rocks in front of the lighthouse from @Image2 | 76 s (76 s); LTX attempt 86 s (164 s) | `03-ingredients/output/comparison.mp4` |
| 4 | First + last frame | Takes a start picture and an end picture and makes the motion in between. | `fal-ai/ltx-2.3-22b/image-to-video` with `end_image_url` | Dusk turns into a stormy night | 117 s (471 s) | `04-keyframes/output/comparison.mp4` |
| 5 | Extend | Keeps a clip going past its last frame. | `fal-ai/ltx-2.3/extend-video` | 5 s more of the same street | 62 s (62 s) | `05-extend/output/comparison.mp4` |
| 6 | Retake | Redoes one stretch of a clip and keeps everything before and after it. | `fal-ai/ltx-2.3/retake-video` | Between 1.5 s and 4.0 s he points at the moon behind him | 61 s (61 s) | `06-retake/output/comparison.mp4` |
| 7 | Restyle | Keeps a clip's motion and gives it a new look. | `fal-ai/ltx-2.3-quality/reference-video-to-video` | The crosswalk as claymation | 48 s (105 s) | `07-restyle/output/comparison.mp4` |
| 8 | Camera control | Moves the camera the way you pick, here a crane shot rising up. | `fal-ai/ltx-2.3-22b/image-to-video` with `camera_lora: "jib_up"` | The camera rises and the lighthouse sinks in the frame | 80 s (80 s) | `08-camera/output/comparison.mp4` |

The full prompts are under Prompts. "fal time" is fal's processing time, the same number each comparison shows in its subtitle. Wall clock adds the time spent waiting in fal's queue.

All eight at once: `output/overview_grid.mp4` (every result in one grid) and `output/overview_montage.mp4` (every comparison back to back).

Colorization is one more LTX 2.3 editing mode: `fal-ai/ltx-2.3-quality/colorization` turns black-and-white footage into color. Demo 01 already shows it, so it isn't rerun here.

## What LTX 2.3 doesn't cover

- Ingredients, meaning several separate references in one shot. LTX 2.3's reference endpoint, `fal-ai/ltx-2.3-quality/ingredient`, takes a single `image_url` (fal describes it as a reference, character sheet or storyboard image). The character and the lighthouse went onto one sheet side by side and it was tried twice, at the default `reference_strength` of 1.0 and again at 0.6. Both times it played the sheet back, two pictures next to each other on white, instead of putting the keeper in front of the lighthouse. So this mode runs on Kling 4.0 (`kling/v4/reference-to-video`), which takes each reference as its own image and lets the prompt call them `@Image1` and `@Image2`. Kling v4 is the newest Kling on fal. The 0.6 LTX attempt sits in the bottom-left panel of the comparison for contrast.
- Every other mode runs on LTX 2.3. No mode was skipped.

Which LTX 2.3 family does what:

- `fal-ai/ltx-2.3-quality/*` does inpaint, outpaint, restyle and the ingredient attempt. Those tools only exist in that family.
- `fal-ai/ltx-2.3-22b/image-to-video`, the open 22B model, does first + last frame (`end_image_url`) and camera control (`camera_lora`). The hosted Pro image-to-video also takes an end image, but only makes 6, 8 or 10 s clips at 1080p or above, and the camera LoRAs are only on the 22B endpoints.
- The hosted Pro endpoints `fal-ai/ltx-2.3/extend-video` and `fal-ai/ltx-2.3/retake-video` do extend and retake. Retake only exists there. The quality and 22B families have extend endpoints too.

`ltx23_endpoints.md` lists all 58 LTX 2.3 endpoints on fal (38 base endpoints and 20 LoRA variants) with their options. A few editing tools there aren't used in this demo: reframe, clean plate (removes a person), day to night, deblur, HDR and render to real.

## Model IDs

| Step | Model | Endpoint | Arguments |
|---|---|---|---|
| Prep: the character | FLUX 3 | `blackforestlabs/flux-3/text-to-image` | `prompt`, `aspect_ratio: "2:3"`, `resolution: "1k"` (832x1248), `output_format: "png"`, `enable_prompt_expansion: false` |
| Prep: the night end frame | FLUX 3 edit | `blackforestlabs/flux-3/edit-image` | `prompt`, `image_urls: [lighthouse still]`, `aspect_ratio: "auto"`, `resolution: "1k"`, `output_format: "png"`, `enable_prompt_expansion: false` |
| Prep: the clay first frame | FLUX 3 edit | `blackforestlabs/flux-3/edit-image` | the same, with `image_urls: [first crosswalk frame]` |
| 1. Inpaint | LTX 2.3 quality | `fal-ai/ltx-2.3-quality/inpaint` | `video_url`, `mask_video_url`, `prompt`, `num_frames: 113`, `frames_per_second: 24` |
| 2. Outpaint | LTX 2.3 quality | `fal-ai/ltx-2.3-quality/outpaint` | `video_url`, `prompt`, `aspect_ratio: "21:9"`, `output_resolution: "720p"`, `num_frames: 113`, `frames_per_second: 24` |
| 3. Ingredients | Kling 4.0 | `kling/v4/reference-to-video` | `prompt`, `image_urls: [character, lighthouse still]`, `duration: 5`, `resolution: "720p"`, `aspect_ratio: "16:9"` |
| 3. Ingredients, LTX attempt | LTX 2.3 quality | `fal-ai/ltx-2.3-quality/ingredient` | `image_url` (the sheet), `prompt`, `reference_strength: 0.6`, `num_frames: 121`, `frames_per_second: 24` |
| 4. First + last frame | LTX 2.3 22B | `fal-ai/ltx-2.3-22b/image-to-video` | `image_url`, `end_image_url`, `prompt`, `video_size: {"width": 1280, "height": 704}`, `num_frames: 121`, `fps: 24` |
| 5. Extend | LTX 2.3 Pro | `fal-ai/ltx-2.3/extend-video` | `video_url`, `prompt`, `duration: 5`, `mode: "end"` |
| 6. Retake | LTX 2.3 Pro | `fal-ai/ltx-2.3/retake-video` | `video_url`, `prompt`, `start_time: 1.5`, `duration: 2.5`, `retake_mode: "replace_video"` (keeps the original audio) |
| 7. Restyle | LTX 2.3 quality | `fal-ai/ltx-2.3-quality/reference-video-to-video` | `video_url`, `image_url` (the clay first frame), `prompt`, `num_frames: 113`, `frames_per_second: 24` |
| 8. Camera control | LTX 2.3 22B | `fal-ai/ltx-2.3-22b/image-to-video` | `image_url`, `prompt`, `camera_lora: "jib_up"`, `camera_lora_scale: 1`, `video_size: {"width": 1280, "height": 704}`, `num_frames: 121`, `fps: 24` |

Every call to a quality or 22B endpoint also sends `generate_audio: false`, `enable_prompt_expansion: false` and `seed: 20261201`, so the model gets the prompt word for word and adds no soundtrack. FLUX 3, Kling v4 and the Pro extend and retake endpoints take no seed. LTX takes frame counts of 8k+1: 113 frames is about 4.7 s and 121 about 5.0 s at 24 fps. Every endpoint's schema was checked on fal before the run.

Made locally, no fal call:

- `input/sign_mask_5s_720p.mp4`: black 1280x720 video with a white box over the Adidas sign above the store entrance (x 472, y 176, 144x108), 120 frames at 23.976 fps to match the crosswalk clip. Made with ffmpeg.
- `input/crosswalk_frame0.png`: the crosswalk clip's first frame, pulled out with ffmpeg. FLUX restyles it into the clay frame.
- `input/ingredients_sheet.png`: the character and the lighthouse side by side on a 1536x896 white sheet, for the single-image LTX endpoint.

## Prompts

Prep, the character (FLUX 3):

> Full-body studio photograph of an elderly lighthouse keeper standing and facing the camera: short grey beard, weathered kind face, bright yellow raincoat and yellow rain hat, dark rubber boots, holding a brass storm lantern in his right hand. Plain light grey seamless background, even soft light, the whole figure in frame with space around it, sharp detail, photorealistic, no text.

Prep, the night end frame (FLUX 3 edit of the lighthouse still):

> Keep the exact same framing, lighthouse, rocks, shoreline and composition. Change the time and weather to a stormy night: dark blue-black sky with heavy storm clouds, rain streaks, much bigger waves smashing on the rocks with tall white spray, no seagulls, and the lighthouse lamp shining brightly with a strong beam of light reaching out to the left across the sea. Photorealistic, no text.

Prep, the clay first frame (FLUX 3 edit of the first crosswalk frame):

> Turn this photo into a claymation stop-motion scene. Keep the exact same composition, camera angle, buildings, signs, cars and every person in the same place and pose. Everything is handmade from plasticine and modelling clay: soft rounded shapes, visible fingerprints and tool marks, slightly chunky proportions, bright saturated colors, miniature film set lighting.

1. Inpaint:

> A bright red rectangular sign with a large white coffee cup icon and no lettering, mounted flat on the grey building facade above the store entrance, daylight, sharp detail, completely still.

2. Outpaint:

> The same busy downtown intersection seen wider: more glass office buildings, storefronts, traffic lights and pedestrians continue naturally on the left and right, same afternoon sunlight, same fixed camera.

3. Ingredients (Kling 4.0):

> The elderly lighthouse keeper from @Image1, in his yellow raincoat and yellow rain hat and carrying his brass storm lantern, walks slowly along the wet rocks toward the camera, with the white lighthouse and the sunset sky from @Image2 behind him. He swings the lantern, waves break on the rocks and throw up spray, and his raincoat flaps in the wind. Cinematic, natural motion, one continuous shot.

3. Ingredients, LTX attempt:

> Reference sheet: an elderly lighthouse keeper with a short grey beard, a yellow raincoat and yellow rain hat, black rubber boots, carrying a brass storm lantern; and a white lighthouse on a dark rocky headland at sunset with waves breaking on the rocks. Generated video: the lighthouse keeper walks slowly along the wet rocks toward the camera, swinging the brass lantern, with the white lighthouse and the pink and orange sunset sky behind him; waves break on the rocks and throw up spray, and his raincoat flaps in the wind. Cinematic, natural motion, one continuous shot.

4. First + last frame:

> The sunset fades into a stormy night: dark clouds roll in over the sky, rain starts to fall, the waves grow bigger and smash against the rocks with tall spray, the seagulls fly away, and the lighthouse lamp brightens and sends a strong beam of light out over the sea. Fixed camera, one continuous shot.

5. Extend:

> The man in the dark shirt keeps walking to the right across the crosswalk, cars keep driving through the intersection from left to right, other pedestrians wait and cross, same fixed street camera, sunny afternoon.

6. Retake:

> The same man keeps talking with the same face, glasses, maroon shirt and studio lighting. While he talks he turns his head, raises his hand and points over his shoulder at the big full moon on the screen behind him, then turns back to the camera.

7. Restyle:

> A claymation stop-motion film of a busy city intersection: handmade plasticine people, cars, a bus and buildings with visible fingerprints and soft clay textures, bright saturated colors, miniature set lighting. Pedestrians walk across the crosswalk and cars drive past exactly as in the source video, same fixed camera.

8. Camera control:

> The camera rises smoothly straight up like a crane shot, revealing more of the sunset sky and clouds as the lighthouse and rocks sink lower in the frame. Waves keep rolling in and breaking on the rocks, the lighthouse lamp glows, seagulls glide. One continuous shot.

## Runtime

`run.py` makes the three FLUX prep images first, in parallel, then sends every mode call at once. A full run takes about 10 min, and most of that is waiting on the slowest call. In this run that was first + last frame, which sat in fal's queue for about 6 min before its 2 min of processing.

| Step | fal processing time | Wall clock (includes queue wait) |
|---|---|---|
| Prep: the character | 14.7 s | 17.6 s |
| Prep: the night end frame | 51.9 s | 58.1 s |
| Prep: the clay first frame | 31.3 s | 34.5 s |
| 1. Inpaint | 154.2 s | 289.1 s |
| 2. Outpaint | 60.5 s | 148.3 s |
| 3. Ingredients (Kling 4.0) | 75.7 s | 75.8 s |
| 3. Ingredients, LTX attempt | 86.5 s | 163.7 s |
| 4. First + last frame | 116.8 s | 471.3 s |
| 5. Extend | 61.8 s | 61.9 s |
| 6. Retake | 60.7 s | 60.8 s |
| 7. Restyle | 47.8 s | 104.8 s |
| 8. Camera control | 79.6 s | 80.4 s |

Times come from fal's request history. This pre-rendered run went through the fal MCP, and three calls were redone along the way (see Earlier attempts), so not every step started at the same moment. No job came close to 20 min.

## What each mode did

- Inpaint: the Adidas sign above the entrance is gone for the whole clip, and the grey wall behind it is filled in cleanly. The prompt asked for a red coffee-cup sign there, and the model didn't paint one, so this is a clean removal rather than a replacement. The output comes back 1280x768 (LTX works in multiples of 32), and the comparison scales it back to 16:9.
- Outpaint: the original sits in the middle of a 21:9 frame (1472x640), and the new strips on both sides match the street, the light and the fixed camera. More buildings, a bus and more people fill the right, and the crowd carries on to the left. Weak spot: a faint see-through figure near the left seam, behind the man in the navy shirt.
- Ingredients: Kling keeps the keeper's face, beard, yellow coat and hat, brass lantern and boots, and puts him on the rocks in front of the lighthouse, hut and fence from demo 07's still, under the same sunset. He walks toward the camera holding the lit lantern while a wave throws spray behind him. The LTX attempt shows the one-image problem: it plays the sheet back, the keeper on the left behind a white haze and the rocks on the right dissolving like watercolor. At strength 1.0 it did the same with white swirls.
- First + last frame: the clip starts on the dusk still and turns into a dark, cloudy night with the lighthouse beam reaching out over the sea. It doesn't land exactly on the end frame: there's no rain, the waves are smaller than in the end picture, a green glow shows up on the water and a soft grey strip runs down the right edge.
- Extend: the first 5 s are the original, frame for frame. The added 5 s keep the fixed camera and the same street: new people cross from the left, cars go by, and the LED sign under the Future Shop logo keeps scrolling, though its new text is gibberish.
- Retake: before 1.5 s and after 4.0 s it's the original clip. In between he raises his hand and points over his shoulder at the moon on the screen, then turns back, and his face, glasses and shirt stay the same. The audio is the original track. The first try asked for the moon on the screen to turn red, and the moon stayed grey. A retake has to blend back into the original at both ends, so a change that would have to last past 4.0 s doesn't take. A gesture that starts and ends in the original pose does.
- Restyle: the whole street turns to clay, and people and cars move where they move in the original. Weak spots: the signs turn into nonsense ("OUTTURE SHOP"), a fast walker on the left smears, the two men in front change shirt colors (the blue polo comes out pink), and the output is only 896x512.
- Camera control: the camera rises like a crane. The lighthouse and rocks sink toward the bottom of the frame and the sunset sky takes over most of the picture, with gulls passing close to the lens. The waves keep moving. Weak spot: a soft grey strip down the right edge, as in first + last frame.

## Earlier attempts

They're kept for the record. `run.py` makes only the final versions.

- `03-ingredients/output/ingredients_ltx_try1_sheet_echo.mp4`: the LTX ingredient call at the default `reference_strength` of 1.0. It replayed the sheet with white swirls, so it was rerun at 0.6.
- Kling's first try failed with a 422 error. The character went in as an "element" with only a front image, and Kling wants a front image plus reference images, or a video. It was retried once with both pictures in `image_urls`, and that's the version shown.
- `06-retake/output/retake_try1_red_moon_ignored.mp4`: the first retake asked for the moon on the screen to turn coppery red. The stretch was redone, but the moon stayed grey and the edit was hard to see.

All three are in `output/run_log.json` with a `status` field.

## Timing in the extend and retake comparisons

The Pro extend and retake endpoints return 1920x1080 video tagged 23 fps, but the frames inside are the source's 23.976 fps frames, one for one. A frame-by-frame check confirms it: the retake output matches the source best with no offset (37.4 dB PSNR, against 34.6 dB one frame off), and so does the extend output (28.9 dB against 24.1 dB). Pairing frames by timestamp would let the output fall about 0.2 s behind by the end of 5 s. So these two comparisons pair frames by count and play at 23.976 fps, as `tools/compare.py` suggests for re-tagged frames. Every other comparison pairs by timestamp at 24 fps, because the inputs are 23.976 fps and the LTX outputs are 24.

## Files

Inputs, in `input/`:

- `crosswalk_5s_720p.mp4` (from demo 02), `crosswalk_pedestrian_5s_720p.mp4` (from demo 03), `talking_head_5s_1080p.mp4` (from demo 04) and `lighthouse_still.png` (demo 07's `input/still.png`, 1360x768).
- `character_keeper.png` (FLUX 3, 832x1248), `lighthouse_night_keyframe.png` (FLUX 3 edit, 1360x768) and `crosswalk_frame0_clay.png` (FLUX 3 edit, 1360x765).
- `sign_mask_5s_720p.mp4`, `crosswalk_frame0.png` and `ingredients_sheet.png`, made locally (see Model IDs).

Results:

- `01-inpaint/output/inpaint.mp4`: 1280x768, 24 fps, 4.7 s, silent.
- `02-outpaint/output/outpaint.mp4`: 1472x640 (21:9), 24 fps, 4.7 s, silent.
- `03-ingredients/output/ingredients.mp4`: Kling 4.0, 1280x720, 24 fps, 5.0 s, with a soundtrack Kling made.
- `03-ingredients/output/ingredients_ltx_sheet.mp4`: the LTX attempt, 1536x896, 24 fps, 5.0 s, silent. `ingredients_ltx_try1_sheet_echo.mp4` is the first LTX try, same format.
- `04-keyframes/output/keyframes.mp4`: 1280x704, 24 fps, 5.0 s, silent.
- `05-extend/output/extend.mp4`: 1920x1080, tagged 23 fps, 241 frames (the source's 119 plus 122 new ones), about 10 s, silent.
- `06-retake/output/retake.mp4`: 1920x1080, tagged 23 fps, 119 frames, about 5 s, with the original audio. `retake_try1_red_moon_ignored.mp4` is the first try, same format.
- `07-restyle/output/restyle.mp4`: 896x512, 24 fps, 4.7 s, silent.
- `08-camera/output/camera.mp4`: 1280x704, 24 fps, 5.0 s, silent.
- `<NN-mode>/output/comparison.mp4`, one per mode: the before/after to show. Each panel is 960x540 under a title band with the mode in plain words and a subtitle with the endpoint and fal processing time. Two-panel comparisons are 1920x612. Three- and four-panel ones are a 2x2 grid at 1920x1224, and three panels leave the bottom-right cell empty. All are silent except retake, which plays the original clip's audio.
- `output/overview_grid.mp4`: every mode's result in a 3x3 grid with the last cell empty, 1920x1248, 24 fps, 4.7 s, silent. The extend cell shows only the added part.
- `output/overview_montage.mp4`: the eight comparisons back to back, each fit into 1920x1080, 24 fps, 44.3 s. The retake section plays the original audio and the rest is silent.
- `output/run_log.json`: request IDs, seeds, prompts and timings for every call, plus the earlier attempts.
- `ltx23_endpoints.md`: every LTX 2.3 endpoint on fal, one line each.
- `run.py`: the script that makes all of the above.

## Re-run

```bash
export FAL_KEY=...
python3 run.py --dry-run                     # print every planned call, run nothing
python3 run.py                               # all eight modes, about 10 min
python3 run.py --mode retake                 # one mode, plus any prep it needs
python3 run.py --mode ingredients --dry-run  # print one mode's calls
python3 run.py --build-only                  # rebuild the comparisons and overviews from files on disk
```

- A full run makes new FLUX prep images and replaces the ones in `input/`. FLUX 3, Kling v4 and the Pro extend and retake endpoints take no seed, so their results change on every run.
- `run.py` sends the final settings above and doesn't repeat the earlier attempts.
- The pre-rendered log has fal's processing times from its request history. A rerun logs wall clock only, because `fal_client.subscribe` doesn't return the request ID, so after a rerun the subtitles show wall clock.
- A `--mode` run keeps the other modes' entries in `run_log.json`.

## What to point at

- Open on `output/overview_grid.mp4`: eight edits on one screen. Then go mode by mode through the comparisons, or play `output/overview_montage.mp4`.
- Inpaint: look above the store entrance. The Adidas sign is gone in the bottom panel, and the mask panel shows that's the only spot the model was allowed to touch. Be upfront that it was asked for a red sign and gave back a blank wall.
- Outpaint: the man in the navy shirt marks the left edge of the original. Everything left of him is new, and so is the bus on the right.
- Ingredients: point at the beard, coat and lantern in the top-left panel and the lighthouse and hut in the top-right one, then at both together in the bottom-right. The bottom-left panel is what LTX 2.3 makes from the same two pictures on one sheet.
- First + last frame: two pictures in, a 5 s clip out. Dusk turns to night in the bottom panel, though it never quite reaches the rainy end frame.
- Extend: the left side freezes at 5 s. The right side keeps going, with new people crossing the street.
- Retake: watch from 1.5 s. He points at the moon and comes back, and the room hears the original audio the whole time.
- Restyle: the same people walk the same paths, now made of clay. The garbled signs give away that it's generated.
- Camera control: the lighthouse sinks as the camera rises. The move comes from one setting, `camera_lora: "jib_up"`.
- The subtitles: each edit took between about 50 s and 2.5 min of fal processing for a 5 s clip.

## Talking point

"Making a clip from scratch is only the start. With one model you can repaint part of a shot, widen it, keep it going, redo two seconds of it, change its whole look or move the camera, and each of those took under three minutes. The one thing LTX 2.3 couldn't do here was mix two separate reference pictures into one shot, so that one's on Kling."
