# SPDX-License-Identifier: GPL-3.0-only
"""LucVoice MVP API: separate a song, convert its vocal, and remix it."""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

import torch
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

ROOT = Path(__file__).resolve().parents[1]
API_KEY = os.getenv("LUCVOICE_API_KEY", "").strip()
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
MAX_SEGMENT_SECONDS = 120.0
ALLOWED_EXTENSIONS = {".wav", ".mp3", ".flac", ".m4a", ".ogg", ".opus", ".aac"}

app = FastAPI(title="LucVoice API", version="0.1.0", description="Authorized singing voice conversion using Seed-VC.")


def _run(command: list[str], *, cwd: Path = ROOT, timeout: int = 900) -> None:
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=504, detail="Audio processing timed out. Try a shorter section or a GPU worker.") from exc
    if result.returncode != 0:
        print("LucVoice command failed:", " ".join(command[:4]), result.stderr[-4000:], file=sys.stderr)
        raise HTTPException(status_code=502, detail="Audio processing failed. Check the service logs and installed model dependencies.")


def _duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != 0:
        raise HTTPException(status_code=400, detail="Could not read the uploaded audio file.")
    try:
        return float(result.stdout.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="The uploaded audio has an invalid duration.") from exc


def _save_upload(upload: UploadFile, destination: Path) -> None:
    total = 0
    with destination.open("wb") as output:
        while True:
            chunk = upload.file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Each audio upload must be 50 MB or smaller.")
            output.write(chunk)
    if total == 0:
        raise HTTPException(status_code=400, detail="The uploaded audio file is empty.")


def _safe_extension(upload: UploadFile) -> str:
    suffix = Path(upload.filename or "audio.wav").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported audio format. Use WAV, MP3, FLAC, M4A, OGG, OPUS, or AAC.")
    return suffix


@app.get("/health")
def health() -> dict[str, str]:
    available = torch.cuda.is_available()
    return {
        "status": "ok",
        "service": "LucVoice",
        "version": "0.1.0",
        "device": "cuda" if available else "cpu",
        "cuda_available": str(available).lower(),
    }


@app.post("/v1/convert-song")
def convert_song(
    song: UploadFile = File(...),
    reference: UploadFile = File(...),
    start_seconds: Optional[float] = Form(None),
    end_seconds: Optional[float] = Form(None),
    voice_use_authorized: bool = Form(False),
    audio_rights_confirmed: bool = Form(False),
    x_api_key: Optional[str] = Header(None),
):
    if not API_KEY:
        raise HTTPException(status_code=503, detail="Set LUCVOICE_API_KEY before enabling the conversion endpoint.")
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key.")
    if not voice_use_authorized:
        raise HTTPException(status_code=400, detail="Confirm that you have permission to use the reference voice.")
    if not audio_rights_confirmed:
        raise HTTPException(status_code=400, detail="Confirm that you have the rights or permission to process the song.")
    if (start_seconds is None) != (end_seconds is None):
        raise HTTPException(status_code=400, detail="Provide both start_seconds and end_seconds, or neither.")
    if start_seconds is not None and (start_seconds < 0 or end_seconds <= start_seconds or end_seconds - start_seconds > MAX_SEGMENT_SECONDS):
        raise HTTPException(status_code=400, detail="The selected section must be positive and no longer than 120 seconds.")
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise HTTPException(status_code=503, detail="FFmpeg and ffprobe must be installed on the worker.")

    work = Path(tempfile.mkdtemp(prefix="lucvoice-"))
    try:
        song_path = work / f"song{_safe_extension(song)}"
        ref_path = work / f"reference{_safe_extension(reference)}"
        _save_upload(song, song_path)
        _save_upload(reference, ref_path)

        ref_duration = _duration(ref_path)
        if not 1.0 <= ref_duration <= 30.0:
            raise HTTPException(status_code=400, detail="Use a clean reference recording between 1 and 30 seconds.")

        if start_seconds is not None:
            total_duration = _duration(song_path)
            if end_seconds > total_duration:
                raise HTTPException(status_code=400, detail="end_seconds is beyond the uploaded song duration.")
            cropped = work / "selected-section.wav"
            _run(["ffmpeg", "-y", "-ss", str(start_seconds), "-i", str(song_path), "-t", str(end_seconds - start_seconds), "-vn", "-ac", "2", "-ar", "44100", str(cropped)], timeout=120)
            processing_source = cropped
        else:
            processing_source = song_path

        separated_dir = work / "separated"
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _run([sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "--device", device, "--out", str(separated_dir), str(processing_source)], timeout=1200)

        vocal_matches = glob.glob(str(separated_dir / "htdemucs" / "*" / "vocals.wav"))
        instrumental_matches = glob.glob(str(separated_dir / "htdemucs" / "*" / "no_vocals.wav"))
        if not vocal_matches or not instrumental_matches:
            raise HTTPException(status_code=502, detail="Demucs did not produce both vocal and instrumental stems.")
        vocal_path = Path(vocal_matches[0])
        instrumental_path = Path(instrumental_matches[0])

        converted_dir = work / "converted"
        converted_dir.mkdir()
        _run([
            sys.executable, "inference.py",
            "--source", str(vocal_path),
            "--target", str(ref_path),
            "--output", str(converted_dir),
            "--diffusion-steps", "40",
            "--length-adjust", "1.0",
            "--inference-cfg-rate", "0.7",
            "--f0-condition", "True",
            "--auto-f0-adjust", "False",
            "--semi-tone-shift", "0",
            "--fp16", "True" if device == "cuda" else "False",
        ], timeout=1800)

        converted_matches = list(converted_dir.glob("*.wav"))
        if not converted_matches:
            raise HTTPException(status_code=502, detail="Seed-VC did not produce a converted vocal track.")
        converted_vocal = converted_matches[0]
        result_path = work / "lucvoice-result.mp3"
        _run([
            "ffmpeg", "-y", "-i", str(instrumental_path), "-i", str(converted_vocal),
            "-filter_complex", "[0:a]volume=1.0[bg];[1:a]volume=1.0[v];[bg][v]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.95[a]",
            "-map", "[a]", "-c:a", "libmp3lame", "-q:a", "2", str(result_path),
        ], timeout=120)

        return FileResponse(
            result_path,
            media_type="audio/mpeg",
            filename="lucvoice-converted-song.mp3",
            background=BackgroundTask(shutil.rmtree, work, ignore_errors=True),
        )
    except Exception:
        shutil.rmtree(work, ignore_errors=True)
        raise
