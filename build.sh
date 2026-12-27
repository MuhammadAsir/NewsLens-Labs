#!/usr/bin/env bash
# Render build command (render.yaml: buildCommand ./build.sh). See docs/DEPLOY.md.
# Exit on the first error, so a half-finished build never goes live.
set -o errexit

# 1. CPU-only torch first, from the PyTorch CPU index only. Plain PyPI torch on Linux is the CUDA build
#    (much bigger, with nvidia-* packages). The version comes from requirements.txt, so it is pinned in one place.
TORCH_PIN=$(grep -E '^torch==' requirements.txt | tr -d '\r')   # e.g. torch==2.15.0+cpu (tr: a Windows checkout may have CRLF)
pip install "${TORCH_PIN%+cpu}" --index-url https://download.pytorch.org/whl/cpu

# 2. Everything else. torch is already installed at the pinned version, so pip keeps the CPU build.
pip install -r requirements.txt

# Stop if a CUDA torch slipped in anyway.
if ! pip freeze | grep -E '^torch==' | grep -q '+cpu'; then
    echo "build.sh: torch is not the +cpu build:" >&2
    pip freeze | grep -E '^torch' >&2 || true
    exit 1
fi

# 3. Static files (WhiteNoise manifest). Node is not used here: static/css/app.built.css is committed.
python manage.py collectstatic --noinput

# 4. Database. Free web services have no pre-deploy command, so migrations run in the build.
python manage.py migrate --noinput
python manage.py clearsessions
python manage.py seed_model_version
