# LucVoice API

Experimental self-hosted singing voice conversion using Seed-VC. A compatible NVIDIA GPU is strongly recommended.

## Docker GPU setup

Requirements: Docker Engine, NVIDIA Container Toolkit, and a compatible NVIDIA driver.

1. Set LUCVOICE_API_KEY to a long random secret in your shell.
2. Run: docker compose up --build
3. Check http://localhost:7860/health. The response reports whether CUDA is available.

The first conversion downloads Seed-VC and Demucs checkpoints. Keep the named Docker volume to cache model files. Keep the API private while testing; public deployment requires HTTPS, a strong API key, request limits, and a GPU worker.

## Convert a song or chorus

POST /v1/convert-song accepts multipart form data:
- song: original song audio
- reference: 1 to 30 seconds of clean reference audio from a speaker whose voice you are authorized to use
- start_seconds and end_seconds: optional pair selecting a section, maximum 120 seconds
- voice_use_authorized=true: confirms permission to use the reference voice
- audio_rights_confirmed=true: confirms rights or permission to process the song
- X-API-Key: configured LUCVOICE_API_KEY

CPU-only conversion may be extremely slow. The service deletes temporary job files after sending the response or if processing fails.

## Limitations

Demucs separates the vocal and instrumental stems. Seed-VC converts only the vocal stem in singing mode, then FFmpeg remixes it with the instrumental. Jobs run synchronously. This MVP has no queue, accounts, rate limiting, persistent voice library, or WhatsApp integration. The GPU image has not yet been built or tested end-to-end.
