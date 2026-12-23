# LucVoice

LucVoice is an experimental, self-hosted singing-voice conversion service built as a clearly identified fork of [Seed-VC](https://github.com/Plachtaa/seed-vc). It adds a small HTTP API for converting an uploaded song section while keeping the separated instrumental.

> **Status: MVP scaffold.** The API code and integration path are in place, but this repository has not yet been deployed or run end-to-end. Audio conversion requires the upstream Python dependencies, FFmpeg, Demucs, model downloads, and preferably a CUDA GPU.

## What it is designed to do

1. Accept a song and a short reference recording of a voice the uploader is authorized to use.
2. Optionally crop the song using `start_seconds` and `end_seconds`, so a chorus or other section can be selected.
3. Separate vocals and accompaniment with Demucs.
4. Convert the vocal stem with Seed-VC's singing-voice mode.
5. Mix the converted vocal with the original instrumental and return an MP3.

The reference recording must be used with the speaker's permission. Upload only audio you own or are authorized to process. Do not use the service to impersonate someone or mislead listeners.

## Run the API

See [`lucvoice_api/README.md`](lucvoice_api/README.md) for setup, environment variables, and the HTTP request format.

## Upstream and license

This repository is a fork of `Plachtaa/seed-vc`. The upstream source and its notices are retained. Seed-VC is distributed under **GNU GPL v3.0**; this fork and its modifications are also provided under GPL-3.0. If you redistribute a modified version, keep the license and copyright notices, mark your changes, and provide the corresponding source as required by the GPL.

Upstream: https://github.com/Plachtaa/seed-vc

## Current limitations

- No hosted GPU worker or public endpoint is configured by this commit.
- The API uses the upstream Seed-VC checkpoint auto-download behavior; first inference can take a while.
- CPU inference may be extremely slow. A CUDA GPU is strongly recommended.
- Song separation quality depends on the input mix. The API is intended for personal experiments with permitted audio, not commercial mastering.
- This MVP processes one job synchronously. It does not yet include a queue, user accounts, persistent voice library, or WhatsApp integration.

## LucCoutinho integration

The planned integration is a separate worker called by the future `!cantar` command. It must not change `!fig`, `!sfig`, or `!zfig`. The WhatsApp bot integration is intentionally not included until the API has been tested on real, authorized sample audio.