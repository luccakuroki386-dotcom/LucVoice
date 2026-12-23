# SPDX-License-Identifier: GPL-3.0-only
"""LucVoice Gradio Space: convert an authorized singing voice and keep the backing track."""

from __future__ import annotations

import spaces
import os
import subprocess
import tempfile
from pathlib import Path

import torch
import gradio as gr

ROOT = Path(__file__).resolve().parent
MAX_UPLOAD_MB = 50
MAX_SECTION_SECONDS = 120
AUDIO_EXTENSIONS = {".wav", ".mp3", ".flac", ".m4a", ".ogg", ".opus", ".aac"}


def run(command: list[str], timeout: int = 1800) -> None:
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        detail = (result.stderr or result.stdout)[-2500:]
        raise RuntimeError(f"Processamento falhou: {detail}")


def duration(path: str) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode:
        raise gr.Error("Não consegui ler a duração do áudio enviado.")
    return float(result.stdout.strip())


@spaces.GPU(duration=300)
def convert_song(song, reference, start_seconds, end_seconds, voice_permission, song_permission):
    """Convert a selected song section to an authorized reference voice and preserve its instrumental."""
    if not voice_permission:
        raise gr.Error("Confirme que tem autorização da pessoa dona da voz de referência.")
    if not song_permission:
        raise gr.Error("Confirme que tem direito ou autorização para processar a música.")
    if not song or not reference:
        raise gr.Error("Envie a música e a gravação de referência.")
    for path in (song, reference):
        if Path(path).suffix.lower() not in AUDIO_EXTENSIONS:
            raise gr.Error("Formato não suportado. Use WAV, MP3, FLAC, M4A, OGG, OPUS ou AAC.")
        if os.path.getsize(path) > MAX_UPLOAD_MB * 1024 * 1024:
            raise gr.Error("Cada áudio deve ter no máximo 50 MB.")

    ref_duration = duration(reference)
    if not 1 <= ref_duration <= 30:
        raise gr.Error("A referência de voz deve ter entre 1 e 30 segundos.")
    total = duration(song)
    start = float(start_seconds or 0)
    end = float(end_seconds or 0)
    if end <= start:
        end = total
    if start < 0 or end > total or end <= start or end - start > MAX_SECTION_SECONDS:
        raise gr.Error("Escolha um trecho válido de até 120 segundos.")

    work = Path(tempfile.mkdtemp(prefix="lucvoice-space-"))
    try:
        selected = work / "selected.wav"
        run(["ffmpeg", "-y", "-ss", str(start), "-i", song, "-t", str(end-start),
             "-vn", "-ac", "2", "-ar", "44100", str(selected)], timeout=180)
        separated = work / "separated"
        run(["python", "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs",
             "--device", "cuda" if torch.cuda.is_available() else "cpu",
             "--out", str(separated), str(selected)], timeout=1200)

        stems = separated / "htdemucs" / selected.stem
        vocal = stems / "vocals.wav"
        instrumental = stems / "no_vocals.wav"
        if not vocal.exists() or not instrumental.exists():
            raise RuntimeError("O separador não gerou as faixas vocal e instrumental.")

        converted_dir = work / "converted"
        converted_dir.mkdir()
        run([
            "python", "inference.py", "--source", str(vocal), "--target", reference,
            "--output", str(converted_dir), "--diffusion-steps", "40",
            "--length-adjust", "1.0", "--inference-cfg-rate", "0.7",
            "--f0-condition", "True", "--auto-f0-adjust", "False",
            "--semi-tone-shift", "0", "--fp16", "True",
        ], timeout=1800)
        converted = list(converted_dir.glob("*.wav"))
        if not converted:
            raise RuntimeError("O Seed-VC não gerou a voz convertida.")

        output = Path(tempfile.gettempdir()) / f"LucVoice-{next(tempfile._get_candidate_names())}.mp3"
        run([
            "ffmpeg", "-y", "-i", str(instrumental), "-i", str(converted[0]),
            "-filter_complex",
            "[0:a]volume=1.0[bg];[1:a]volume=1.0[v];"
            "[bg][v]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "libmp3lame", "-q:a", "2", str(output),
        ], timeout=180)
        return str(output)
    except Exception as exc:
        raise gr.Error(str(exc)) from exc


with gr.Blocks(title="LucVoice") as demo:
    gr.Markdown(
        "# LucVoice\n"
        "### Troca de voz em músicas, preservando o instrumental\n"
        "Envie a música, uma referência de voz autorizada e selecione o trecho. "
        "A referência deve ser uma gravação de 1 a 30 segundos."
    )
    with gr.Row():
        song = gr.Audio(label="Música original", type="filepath", sources=["upload"])
        reference = gr.Audio(label="Referência de voz (com autorização)", type="filepath", sources=["upload"])
    with gr.Row():
        start = gr.Number(label="Início do trecho (segundos)", value=0, minimum=0)
        end = gr.Number(label="Fim do trecho (segundos)", value=30, minimum=1)
    voice_permission = gr.Checkbox(label="Tenho autorização da pessoa para usar esta voz.")
    song_permission = gr.Checkbox(label="Tenho direito ou autorização para processar esta música.")
    submit = gr.Button("Converter música", variant="primary")
    result = gr.Audio(label="Resultado LucVoice", type="filepath")
    submit.click(
        convert_song,
        inputs=[song, reference, start, end, voice_permission, song_permission],
        outputs=result,
    )
    gr.Markdown(
        "**Limites do protótipo:** até 50 MB por arquivo e 120 segundos por conversão. "
        "A primeira execução baixa os modelos e pode demorar. GPU é recomendada; CPU pode ser muito lenta. "
        "O ZeroGPU gratuito tem cota diária limitada. Não use vozes sem autorização nem arquivos sem permissão."
    )

if __name__ == "__main__":
    demo.queue(max_size=2).launch()
