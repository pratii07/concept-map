"""
Main entry point for the Speech-to-Text backend application.
"""

from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from services.speech_to_text import transcribe_audio
from services.text_to_speech import text_to_speech


app = FastAPI()

# Enable CORS for local testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files (outputs folder for audio)
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")


@app.get("/")
def read_root():
    return FileResponse("index.html")


@app.post("/speech")
def speech_endpoint(file: UploadFile = File(...)):
    upload_dir = Path("uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / file.filename
    with file_path.open("wb") as buffer:
        buffer.write(file.file.read())

    # Step 1: Convert audio to text
    transcript = transcribe_audio(str(file_path))

    # TODO:
    # Replace transcript with AI response after LLM integration.
    # Example:
    #   ai_response = generate_response(transcript)  # LLM call
    #   audio_path = text_to_speech(ai_response)
    # For now, we use the raw transcript for temporary testing.
    
    # Step 2: Convert text to audio (temporary: uses raw transcript)
    audio_path = text_to_speech(transcript)

    return {"status": "success", "transcript": transcript, "audio_path": audio_path}
