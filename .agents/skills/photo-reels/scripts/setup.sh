#!/usr/bin/env bash
# One-time setup for a photo-reels session (CPU only, no GPU needed).
#   bash setup.sh <work_dir>
# Installs the Python packages and downloads the marker font into <work_dir>/fonts.
set -euo pipefail
WORK="${1:?usage: setup.sh <work_dir>}"
mkdir -p "$WORK/fonts"

# torch + torchvision must come from the same CPU index or torchvision fails with "operator torchvision::nms does not exist"
python3 -c "import torch, torchvision" 2>/dev/null || \
  pip install -q torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -q transformers scipy opencv-python-headless pillow-heif numpy pillow

# Permanent Marker (Apache-2.0, Google Fonts) for the hand-drawn notes
if [ ! -s "$WORK/fonts/PermanentMarker-Regular.ttf" ]; then
  curl -sSL -o "$WORK/fonts/PermanentMarker-Regular.ttf" \
    "https://raw.githubusercontent.com/google/fonts/main/apache/permanentmarker/PermanentMarker-Regular.ttf"
fi
python3 -c "
from PIL import ImageFont; ImageFont.truetype('$WORK/fonts/PermanentMarker-Regular.ttf', 40)
import torch, torchvision, transformers, cv2, scipy, pillow_heif
print('setup ok: torch', torch.__version__, '| transformers', transformers.__version__)"
command -v ffmpeg >/dev/null || { echo "ffmpeg is required"; exit 1; }
