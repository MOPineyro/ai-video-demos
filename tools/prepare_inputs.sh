#!/usr/bin/env bash
# Download the public-domain / CC0 source clips and cut every demo input.
# Run from the repo root: bash tools/prepare_inputs.sh
# The inputs are already in each demo's input/ folder; this script documents
# exactly how they were made so they can be rebuilt on another machine.
set -euo pipefail
cd "$(dirname "$0")/.."

fetch() {  # fetch DIR NAME URL: one new directory per download
  mkdir -p "_downloads/$1"
  [ -f "_downloads/$1/$2" ] || curl -fL --retry 3 -o "_downloads/$1/$2" "$3"
}

fetch safety_last safety_last_1923.mp4 \
  "https://archive.org/download/safety-last-1923_202610/Safety%20Last%21%20%281923%29.mp4"
fetch crosswalk crosswalk.webm \
  "https://upload.wikimedia.org/wikipedia/commons/d/d2/DiagonalCrosswalkYongeDundas.webm"
fetch ernie ernie_wright.webm \
  "https://upload.wikimedia.org/wikipedia/commons/8/85/NASA_Interview_Opportunity-_Watch_A_Red_Moon_Dance_Across_The_Sky_THIS_Friday_%28SVS14791_-_Ernie_Wright_lunar_eclipse%29.webm"

SL=_downloads/safety_last/safety_last_1923.mp4
CW=_downloads/crosswalk/crosswalk.webm
ER=_downloads/ernie/ernie_wright.webm
FF=(ffmpeg -y -v error)

# 01: 6 s of the clock scene. Raw cut, plus the model input (16:9 crop, 24 fps, 145 frames).
"${FF[@]}" -ss 3851 -i "$SL" -t 6 -an -c:v libx264 -crf 16 -pix_fmt yuv420p \
  01-restore-1923/input/safety_last_6s_original.mp4
"${FF[@]}" -ss 3851 -i "$SL" -t 6.1 -vf "fps=24,crop=854:480:53:0,setsar=1" -frames:v 145 -an \
  -c:v libx264 -crf 14 -pix_fmt yuv420p 01-restore-1923/input/safety_last_6s_24fps_16x9.mp4

# 02: crosswalk 0 to 5 s at 720p, with street audio.
"${FF[@]}" -ss 0 -i "$CW" -t 5 -vf "scale=1280:720:flags=lanczos,setsar=1" \
  -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 128k 02-one-prompt-three-editors/input/crosswalk_5s_720p.mp4

# 03: crosswalk 10.5 to 15.5 s at 720p (the segment with the pedestrian to remove).
"${FF[@]}" -ss 10.5 -i "$CW" -t 5 -vf "scale=1280:720:flags=lanczos,setsar=1" -an \
  -c:v libx264 -crf 16 -pix_fmt yuv420p 03-remove-object/input/crosswalk_pedestrian_5s_720p.mp4

# 04: 5 s talking head at 1080p, plus the lighting sphere.
"${FF[@]}" -ss 18 -i "$ER" -t 5 -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 128k \
  04-relight-reframe/input/talking_head_5s_1080p.mp4
python3 -I tools/make_sphere.py 04-relight-reframe/input/lighting_sphere_warm_left_blue_rim.png

# 05: 1080p ground truth. run.py makes the 854x480 copy and the bicubic baseline.
"${FF[@]}" -ss 36 -i "$CW" -t 5 -an -c:v libx264 -crf 12 -pix_fmt yuv420p \
  05-upscaler-shootout/input/ground_truth_1080p.mp4
"${FF[@]}" -i 05-upscaler-shootout/input/ground_truth_1080p.mp4 -vf "scale=854:480:flags=lanczos,setsar=1" -an \
  -c:v libx264 -crf 14 -pix_fmt yuv420p 05-upscaler-shootout/input/degraded_480p.mp4

# 06: 10.4 s talking head with English audio.
"${FF[@]}" -ss 18 -i "$ER" -t 10.4 -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 160k \
  06-dub-spanish/input/talking_head_10s_en.mp4

echo "inputs ready"
