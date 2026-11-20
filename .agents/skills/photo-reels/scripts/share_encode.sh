#!/usr/bin/env bash
# Shrink a finished render for posting/sharing. The film grain makes the master ~180 MB for 23 s;
# 18 Mbps is visually identical on a phone (Instagram/TikTok/Facebook recompress to far less anyway).
#   bash share_encode.sh <in.mp4> <out.mp4> [bitrate, default 18M]
set -euo pipefail
B="${3:-18M}"
ffmpeg -v error -y -i "$1" -c:v libx264 -preset slow -b:v "$B" -maxrate 24M -bufsize 36M \
  -pix_fmt yuv420p -profile:v high -an -movflags +faststart "$2"
ls -la "$2"
