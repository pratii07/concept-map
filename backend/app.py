from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv
from pathlib import Path
import os

from app.services.knowledge_manager import KnowledgeManager

# Load .env from the project root (same folder as this file)
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = FastAPI()

# Initialize KnowledgeManager for topic lookups
knowledge_manager = KnowledgeManager()

# Get API key
api_key = os.getenv("DEEPSEEK_API_KEY")

# Debugging
print("Current Directory:", os.getcwd())
print("Looking for .env at:", BASE_DIR / ".env")

if api_key:
    print("SUCCESS: DEEPSEEK_API_KEY loaded successfully.")
    # print("Key starts with:", api_key[:10] + "...")
else:
    print("ERROR: DEEPSEEK_API_KEY not found!")
    print("Make sure your .env file exists in:", BASE_DIR)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "status": "running",
        "api_key_loaded": api_key is not None
    }

@app.get("/ui", response_class=HTMLResponse, tags=["UI"])
def ui_page():
    """Serve the topic UI page."""
    html_path = BASE_DIR / "topic_ui.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))

@app.get("/topic", tags=["Knowledge"])
def get_topic(topic: str = Query(..., min_length=1, description="Topic name from the UI")):
    """Return the stored lesson text for a UI-provided topic."""
    lesson = knowledge_manager.get_topic(topic)
    if lesson is None:
        raise HTTPException(status_code=404, detail=f"Topic '{topic}' not found in knowledge base.")
    return {"topic": topic.strip(), "lesson": lesson}