# Voz feminina em tempo real

Você fala no microfone e sai com o timbre da voz feminina de referência, usando o Seed-VC.

## O que precisa
- PC com Windows e placa NVIDIA (referência testada pelo Seed-VC: RTX 3060 de notebook, cerca de 430 ms mais uns 100 ms do aparelho de áudio)
- Python 3.10
- Uma gravação de 3 a 30 segundos de uma mulher que autorizou o uso da voz, sem música nem ruído
- [VB-CABLE](https://vb-audio.com/Cable/), para usar no Discord, jogos e lives

## Como usar
1. Baixe o repositório (Code > Download ZIP) e extraia.
2. Abra `instalar_windows.bat` e espere terminar.
3. Abra `iniciar_voz_feminina.bat` e arraste o áudio de referência quando pedir. Na primeira vez, os modelos são baixados.
4. Na janela, escolha seu microfone na entrada e **CABLE Input** na saída. Clique em **Start Voice Conversion**.
5. No Discord ou no jogo, escolha **CABLE Output** como microfone.

Para trocar de voz: `.venv\Scripts\python preparar_voz.py`

## Se falhar
- Voz picotando: o *Inference time* está maior que o *Block time*. Aumente o *Block time* ou baixe *Diffusion steps* para 6.
- Voz pouco parecida: use uma referência mais limpa.

## Aviso
Não use a voz para se passar por alguém ou enganar pessoas.
