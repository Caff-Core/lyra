#!/usr/bin/env bash
# Regenerates the synthetic, distributable audio fixture. Requires ffmpeg.
# tone-20s.mp3: 20 s, mono, 22.05 kHz, a 440 Hz tone whose pitch steps up
# every 4 s so lyric changes are audible when checking sync by ear.
set -euo pipefail
cd "$(dirname "$0")"
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "aevalsrc=0.3*sin(2*PI*(440+110*floor(t/4))*t):s=22050:d=20" \
  -ac 1 -c:a libmp3lame -b:a 32k \
  tone-20s.mp3
echo "wrote $(pwd)/tone-20s.mp3"
