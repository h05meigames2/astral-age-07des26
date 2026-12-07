#!/bin/bash
# Build Astral Age video.mp4 (60 s, 720x1280, 24 fps) + keyframes.jpg sheet.
# Run from the repo directory.
set -e
cd "$(dirname "$0")"
python3 audio.py
python3 render.py 2> render-progress.log | ffmpeg -v error -y \
  -f rawvideo -pix_fmt rgb24 -s 720x1280 -r 24 -i - \
  -i audio.wav -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p \
  -c:a aac -b:a 128k -shortest -movflags +faststart video.mp4
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
rm -f still-*.png
echo "duration=$D"
ffprobe -v error -show_entries stream=codec_name,width,height,duration,codec_type -show_entries format=duration,size -of default=noprint_wrappers=1 video.mp4
ls -la video.mp4 keyframes.jpg
