# Hackathon Hub

A local, offline-first AI hackathon infrastructure — one FastAPI service backed by Ollama, Faster-Whisper, and Piper, fronted by Caddy as a reverse proxy. Runs entirely on a single Windows machine, no cloud dependencies, no Docker.

**Stack:** FastAPI · Ollama · Faster-Whisper · Piper TTS · Caddy

---

## What this provides

| Endpoint | Purpose |
|---|---|
| `GET /` | Landing page (Hackathon Hub) |
| `GET /problems` | Problem statement / persona selection page |
| `GET /health` | Service health check |
| `POST /chat` | Text chat via Ollama (`gemma3:4b`) |
| `POST /vision` | Image understanding via Ollama (`llava:7b`) |
| `POST /transcribe` | Speech-to-text via Faster-Whisper |
| `POST /tts` | Text-to-speech via Piper (returns WAV) |
| `POST /upload` | Team submission upload (zip) |
| `GET /docs` | Auto-generated Swagger UI |

---

## 1. Prerequisites (software)

Install these on the host machine (Windows 10/11) **before** cloning this repo:

| Software | Notes |
|---|---|
| [Git](https://git-scm.com/download/win) | Accept installer defaults |
| [Python 3.13](https://www.python.org/downloads/windows/) | ⚠️ Check **"Add python.exe to PATH"** during install — see [Troubleshooting](#troubleshooting) if missed |
| [Ollama](https://ollama.com/download/windows) | Local LLM runtime |
| [Caddy](https://caddyserver.com/download) | Reverse proxy / static server — download the Windows binary, no install needed |
| [Microsoft Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe) | Required by `ctranslate2` (Faster-Whisper dependency) — install this even if not prompted |

Optional but recommended:
- [VS Code](https://code.visualstudio.com/) with the Python + Pylance extensions

---

## 2. Repo / folder structure

```
C:\Hackathon
├── api\
│   ├── main.py
│   └── static\
│       ├── index.html
│       └── problem_statements.html
├── caddy\
│   └── caddy.exe
├── models\
│   └── piper\
│       ├── en_voice.onnx
│       └── en_voice.onnx.json
├── uploads\
├── venv\
└── requirements.txt
```

Clone this repo into `C:\Hackathon` (or update paths in `main.py` if you use a different root).

---

## 3. Python environment setup

```powershell
cd C:\Hackathon

# Allow venv activation scripts to run for this session only (safe, resets on close)
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

python -m venv venv
venv\scripts\activate
```

> If `python` isn't recognized after install, use the `py` launcher instead (`py -m venv venv`) — this usually means PATH wasn't set during install. See [Troubleshooting](#troubleshooting).

Install dependencies:

```powershell
pip install fastapi uvicorn python-multipart requests aiofiles faster-whisper piper-tts pillow
pip freeze > requirements.txt
```

Or, once cloned:

```powershell
pip install -r requirements.txt
```

---

## 4. Models to download

### Ollama models

```powershell
ollama pull gemma3:4b      # text chat
ollama pull llava:7b       # vision — official multimodal model, required for /vision
```

> ⚠️ Do **not** substitute community GGUF vision imports (e.g. quantized SmolVLM builds) unless you've confirmed they register as multimodal in Ollama — many return `"model does not support multimodal requests"` even though they load. `llava:7b` is confirmed working.

Verify:

```powershell
ollama list
```

### Faster-Whisper

No manual download needed — the `small` model (~500MB) auto-downloads from Hugging Face on the first `/transcribe` call. Ensure the machine has internet access the first time it runs.

### Piper TTS voice

```powershell
mkdir C:\Hackathon\models\piper -Force
cd C:\Hackathon\models\piper
curl.exe -L -o en_voice.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx
curl.exe -L -o en_voice.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx.json
```

---

## 5. Running everything

Open **three** PowerShell windows/tabs:

**Window 1 — FastAPI**
```powershell
cd C:\Hackathon\api
venv\scripts\activate
uvicorn main:app --host 0.0.0.0 --port 8000
```

**Window 2 — Caddy (reverse proxy, port 80 → 8000)**
```powershell
cd C:\Hackathon\caddy
.\caddy.exe reverse-proxy --from :80 --to :8000
```

**Window 3 — Ollama** (usually runs as a background service after install; if not, start manually)
```powershell
ollama serve
```

Then visit:
- `http://localhost/` — landing page
- `http://localhost/docs` — Swagger API docs
- `http://localhost/problems` — persona / problem statement page

---

## 6. Making it available on the network

Find the host machine's IP:

```powershell
ipconfig
```

Look for `IPv4 Address` under the active Wi-Fi/Ethernet adapter (e.g. `192.168.1.42`). Share this with participants:

```
http://192.168.1.42
```

> `.local` hostnames (mDNS) aren't reliably supported on Windows without extra software. If you want `http://hackathon.local` specifically, each participant device needs a manual `hosts` file entry mapping the name to the IP — not recommended for events with more than a handful of people. Distributing the IP directly is the simpler, zero-setup option.

---

## 7. Testing checklist

Before participants arrive, verify each of these:

- [ ] `http://<host-ip>/` loads the landing page
- [ ] `http://<host-ip>/docs` loads Swagger UI
- [ ] `GET /health` returns `{"status": "ok"}`
- [ ] `POST /chat` returns a response from `gemma3:4b`
- [ ] `POST /vision` accepts an image + prompt and returns a description
- [ ] `POST /transcribe` converts a short `.wav` clip to text
- [ ] `POST /tts` returns playable audio (verify via `curl` + a media player, **not** Swagger's built-in player — see note below)
- [ ] `POST /upload` stores a zip file under `C:\Hackathon\uploads\`
- [ ] `http://<host-ip>/problems` loads and all persona cards open correctly

---

## 8. Troubleshooting

**`python`/`pip` not recognized in PowerShell**
Python wasn't added to PATH during install. Either use the `py` launcher (`py -m pip install ...`), or re-run the Python installer, choose "Modify," and check "Add python.exe to PATH."

**`venv\scripts\activate` blocked — `UnauthorizedAccess` / `PSSecurityException`**
Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first, then retry. This only affects the current PowerShell session.

**`FileNotFoundError: Could not find module ...ctranslate2.dll`**
Missing Visual C++ Redistributable. Install [vc_redist.x64.exe](https://aka.ms/vs/17/release/vc_redist.x64.exe) and retry — no reboot usually required.

**`/vision` returns `KeyError: 'message'` or a 500 error**
Ollama returned an error object instead of a chat response — almost always means the loaded model doesn't actually support multimodal input. Confirm with:
```powershell
curl.exe http://localhost:11434/api/tags
```
Switch to `llava:7b` if using a community GGUF vision import.

**`/tts` returns a 200 with no audio, or `wave.Error: # channels not specified`**
Piper's Python API returns a generator of `AudioChunk` objects — it does not write directly into a wave file handle. Pull `sample_channels`, `sample_width`, and `sample_rate` from the chunk itself:
```python
chunks = list(piper_voice.synthesize(text))
wav_file.setnchannels(chunks[0].sample_channels)
wav_file.setsampwidth(chunks[0].sample_width)
wav_file.setframerate(chunks[0].sample_rate)
for chunk in chunks:
    wav_file.writeframes(chunk.audio_int16_bytes)
```

**`/tts` response looks blank in Swagger UI**
Known Swagger limitation with binary audio responses — the player often fails to render even when the response is valid. Confirm with:
```powershell
curl.exe -X POST http://localhost:8000/tts -F "text=hello world" -o output.wav
```
Then play `output.wav` directly in a media player.

**High RAM usage / slow first response after switching models**
Ollama swaps models in and out of memory on demand. On a 16GB machine running `gemma3:4b` and `llava:7b`, expect a delay on the first call after switching between them — this is expected, not a bug.

---

## 9. Notes for future contributors

- This setup deliberately avoids Docker to reduce moving parts during a time-boxed event — all services run as native Windows processes.
- All models run on CPU; no GPU acceleration is configured or required.
- `main.py` currently loads the Whisper and Piper models once at startup (not per-request) to keep response times reasonable — keep this pattern if extending the API.
- `/apps` (serving deployed team projects) and `/uploads` (listing submissions) are linked from the landing page but not yet implemented — natural next milestones if extending this repo.