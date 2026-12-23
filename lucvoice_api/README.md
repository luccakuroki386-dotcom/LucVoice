# LucVoice API (MVP)

This API wraps the upstream Seed-VC singing conversion workflow. It is an experimental scaffold, not a hosted service. Use a machine with a supported PyTorch environment and preferably an NVIDIA CUDA GPU.

## Requirements

- Python 3.10 (the upstream project recommends it)
- The dependencies from the repository root: `pip install -r requirements.txt`
- API dependencies: `pip install -r lucvoice_api/requirements.txt`
- Demucs: `pip install demucs`
- FFmpeg and ffprobe installed and available on `PATH`
- Enough disk space for model checkpoints, temporary stems, and outputs

The first conversion downloads upstream checkpoints from Hugging Face. The API selects the upstream singing model by enabling `--f0-condition True`.

## Start locally

From the repository root:

```bash
export LUCVOICE_API_KEY='replace-with-a-long-random-secret'
uvicorn lucvoice_api.main:app --host 127.0.0.1 --port 7860
```

Keep the service bound to localhost while testing. Do not expose it publicly without HTTPS, a strong API key, request limits, and a GPU worker with appropriate capacity.

Health check:

```bash
curl http://127.0.0.1:7860/health
```

## Convert a song or chorus

`POST /v1/convert-song` accepts multipart form data:

- `song`: original song audio
- `reference`: 1 to 30 seconds of clean reference audio from a speaker whose voice you are authorized to use
- `start_seconds` and `end_seconds`: optional pair to select a section, such as a chorus (maximum 120 seconds)
- `voice_use_authorized=true`: confirms permission to use the reference voice
- `audio_rights_confirmed=true`: confirms you have rights or permission to process the song
- `X-API-Key`: the configured `LUCVOICE_API_KEY`

Example:

```bash
curl -X POST http://127.0.0.1:7860/v1/convert-song \
  -H 'X-API-Key: replace-with-a-long-random-secret' \
  -F 'song=@song.mp3' \
  -F 'reference=@authorized-reference.wav' \
  -F 'start_seconds=45' \
  -F 'end_seconds=75' \
  -F 'voice_use_authorized=true' \
  -F 'audio_rights_confirmed=true' \
  --output converted-song.mp3
```

If no segment is specified, the full uploaded track is processed. CPU-only conversion may be very slow. The service deletes its temporary job directory after the response is sent or if processing fails.

## API behavior and limitations

- Demucs separates the source into `vocals.wav` and `no_vocals.wav`.
- Seed-VC converts only the vocal stem using singing mode, then FFmpeg mixes it with the original instrumental stem.
- Jobs run synchronously in the request process. This MVP has no queue, persistence, multi-user auth, rate limiting, or WhatsApp bot integration.
- Do not upload audio you do not own or have permission to process, and do not use a reference voice without the speaker's permission.
- The project has not yet been tested end-to-end in a GPU environment. Validate output quality and resource use before connecting it to LucCoutinho.

See the root [`LUCVOICE.md`](../LUCVOICE.md) for project status and upstream license information.