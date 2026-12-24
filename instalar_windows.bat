@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.10 -m venv .venv || goto erro
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip || goto erro
pip install torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 --index-url https://download.pytorch.org/whl/cu121 || goto erro
pip install -r requirements.txt FreeSimpleGUI==5.1.1 sounddevice==0.5.0 modelscope==1.18.1 funasr==1.1.5 torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 || goto erro
python -c "import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)" || echo AVISO: placa NVIDIA nao detectada. O tempo real vai travar.
echo Instalacao concluida. Agora abra iniciar_voz_feminina.bat
pause
exit /b 0
:erro
echo A instalacao falhou. Copie a mensagem acima.
pause
exit /b 1
