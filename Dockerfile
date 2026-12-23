# SPDX-License-Identifier: GPL-3.0-only
FROM nvidia/cuda:12.4.1-cudnn-runtime-ubuntu22.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/opt/lucvoice/cache/huggingface HF_HUB_CACHE=/opt/lucvoice/cache/huggingface/hub
RUN apt-get update && apt-get install -y --no-install-recommends python3.10 python3-pip ffmpeg git ca-certificates libsndfile1 libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN python3 -m pip install --upgrade pip setuptools wheel \
 && python3 -m pip install torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 --index-url https://download.pytorch.org/whl/cu124 \
 && sed -E '/^(torch|torchvision|torchaudio)([ =<>]|$)/d' requirements.txt > /tmp/seed-vc-requirements.txt \
 && python3 -m pip install -r /tmp/seed-vc-requirements.txt \
 && python3 -m pip install -r lucvoice_api/requirements.txt demucs==4.0.1
EXPOSE 7860
CMD ["python3", "-m", "uvicorn", "lucvoice_api.main:app", "--host", "0.0.0.0", "--port", "7860"]
