# SPDX-License-Identifier: GPL-3.0-only
"""Prepara a voz feminina de referência e os ajustes de tempo real."""
import json
import shutil
import sys
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "configs" / "inuse" / "config.json"

PRESET = {
    "sr_type": "sr_model",
    "diffusion_steps": 10,
    "inference_cfg_rate": 0.7,
    "max_prompt_length": 3.0,
    "block_time": 0.18,
    "crossfade_length": 0.04,
    "extra_time_ce": 2.5,
    "extra_time": 0.5,
    "extra_time_right": 0.02,
}


def main() -> None:
    if len(sys.argv) > 1:
        caminho = sys.argv[1]
    else:
        caminho = input("Arraste aqui o áudio da voz feminina e aperte Enter: ")
    origem = Path(caminho.strip().strip('"'))
    if not origem.is_file() or origem.suffix.lower() not in {".wav", ".mp3", ".flac"}:
        sys.exit("Escolha um arquivo WAV, MP3 ou FLAC que exista.")
    segundos = sf.info(str(origem)).duration
    if not 3 <= segundos <= 30:
        sys.exit(f"O áudio tem {segundos:.1f} s. Use de 3 a 30 segundos.")

    pasta = ROOT / "voz_referencia"
    pasta.mkdir(exist_ok=True)
    destino = pasta / f"voz{origem.suffix.lower()}"
    if origem.resolve() != destino.resolve():
        shutil.copy(origem, destino)

    dados = {}
    if CONFIG.is_file():
        dados = json.loads(CONFIG.read_text(encoding="utf-8"))
    for chave in ("sg_hostapi", "sg_input_device", "sg_output_device"):
        dados.setdefault(chave, "")
    dados.setdefault("sg_wasapi_exclusive", False)
    dados.update(PRESET)
    # Caminho relativo: a interface recusa acentos no caminho.
    dados["reference_audio_path"] = destino.relative_to(ROOT).as_posix()
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(dados, indent=2), encoding="utf-8")
    print("Voz configurada.")


if __name__ == "__main__":
    main()
