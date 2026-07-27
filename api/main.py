from fastapi import FastAPI
from pydantic import BaseModel
import requests
from fastapi import UploadFile, File, Form
import base64
import os
from datetime import datetime
from fastapi.responses import FileResponse
from faster_whisper import WhisperModel
from piper import PiperVoice
from fastapi.responses import Response
import io
import wave

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = FastAPI()
VISION_MODEL = "llava:7b"
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "gemma3:4b"

#UPLOAD_DIR = "C:/Hackathon/uploads"
UPLOAD_DIR = os.path.join(BASE_DIR, "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Load once at startup (not per-request — keeps things fast)
whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
# piper_voice = PiperVoice.load("C:/Hackathon/models/piper/en_voice.onnx")
piper_voice = PiperVoice.load(os.path.join(BASE_DIR, "..", "models", "piper", "en_voice.onnx"))

class ChatRequest(BaseModel):
    message: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chat")
def chat(req: ChatRequest):
    resp = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "messages": [{"role": "user", "content": req.message}],
        "stream": False
    })
    data = resp.json()
    return {"response": data["message"]["content"]}

@app.post("/vision")
async def vision(image: UploadFile = File(...), prompt: str = Form(...)):
    image_bytes = await image.read()
    image_b64 = base64.b64encode(image_bytes).decode("utf-8")

    resp = requests.post(OLLAMA_URL, json={
        "model": VISION_MODEL,
        "messages": [{
            "role": "user",
            "content": prompt,
            "images": [image_b64]
        }],
        "stream": False
    })
    data = resp.json()
    print("OLLAMA RAW RESPONSE:", data)  # temporary debug line
    return {"response": data["message"]["content"]}

@app.post("/upload")
async def upload(team_name: str = Form(...), zip_file: UploadFile = File(...)):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{team_name}_{timestamp}.zip"
    filepath = os.path.join(UPLOAD_DIR, filename)

    contents = await zip_file.read()
    with open(filepath, "wb") as f:
        f.write(contents)

    return {"status": "uploaded", "filename": filename}

@app.get("/")
def landing_page():
    return FileResponse("static/index.html")

@app.get("/problems")
def problems_page():
    return FileResponse("static/problem_statements.html")

@app.post("/transcribe")
async def transcribe(audio: UploadFile = File(...)):
    contents = await audio.read()
    temp_path = "temp_audio.wav"
    with open(temp_path, "wb") as f:
        f.write(contents)

    segments, info = whisper_model.transcribe(temp_path)
    text = " ".join([seg.text for seg in segments])
    return {"text": text.strip()}

@app.post("/tts")
def tts(text: str = Form(...)):
    chunks = list(piper_voice.synthesize(text))

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(chunks[0].sample_channels)
        wav_file.setsampwidth(chunks[0].sample_width)
        wav_file.setframerate(chunks[0].sample_rate)
        for chunk in chunks:
            wav_file.writeframes(chunk.audio_int16_bytes)

    buffer.seek(0)
    return Response(content=buffer.read(), media_type="audio/wav")