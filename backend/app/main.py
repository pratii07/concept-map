from typing import List

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, root_validator
from pathlib import Path

from app.services.knowledge_manager import KnowledgeManager
from brain import Brain
from deepseek_service import generate_response
from prompt_service import get_system_prompt
from workflow import Workflow

class ChatRequest(BaseModel):
    topic: str
    message: str

    @root_validator(pre=True)
    def normalize_keys(cls, values):
        if "user_message" in values and "message" not in values:
            values["message"] = values.pop("user_message")
        if "user message" in values and "message" not in values:
            values["message"] = values.pop("user message")
        return values


class TopicRequest(BaseModel):
    topic: str
    user_message: str

    @root_validator(pre=True)
    def normalize_keys(cls, values):
        if "message" in values and "user_message" not in values:
            values["user_message"] = values.pop("message")
        if "user message" in values and "user_message" not in values:
            values["user_message"] = values.pop("user message")
        return values


class AnswerRequest(BaseModel):
    topic: str
    student_answer: str

    @root_validator(pre=True)
    def normalize_student_answer_key(cls, values):
        if "student answer" in values and "student_answer" not in values:
            values["student_answer"] = values.pop("student answer")
        if "student-answer" in values and "student_answer" not in values:
            values["student_answer"] = values.pop("student-answer")
        return values


Brain.process = Brain.respond

BASE_DIR = Path(__file__).resolve().parents[1]

# Initialize FastAPI app
app = FastAPI(
    title="AI Tutor Brain API",
    description="Backend API for an AI Tutor powered by DeepSeek, ChromaDB, and LangChain",
    version="0.1.0",
)

# Set up CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static assets (JS, CSS, etc.) from the project-root static/ directory
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)  # create the folder if it doesn't exist yet
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", tags=["Health"])
async def root():
    """
    Health check endpoint to verify the API is running.
    """
    return {
        "status": "online",
        "message": "Welcome to the AI Tutor Brain API",
        "version": "0.1.0",
    }

knowledge_manager = KnowledgeManager()
brain = Brain()
workflow = Workflow(brain=brain)

@app.get("/ui", response_class=HTMLResponse, tags=["UI"])
async def ui_page():
    html_path = BASE_DIR / "topic_ui.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))

@app.get("/topic", tags=["Knowledge"])
async def get_topic(topic: str = Query(..., min_length=1, description="Topic name from the UI")):
    lesson = knowledge_manager.get_topic(topic)
    if lesson is not None:
        return {"topic": topic.strip(), "lesson": lesson}

    system_prompt = get_system_prompt()
    prompt = f"{system_prompt}\n\nTopic:\n{topic.strip()}"
    response = generate_response(prompt)
    return {"topic": topic.strip(), "lesson": response, "source": "llm"}

@app.post("/chat", tags=["Chat"])
async def chat(request: ChatRequest):
    try:
        response = brain.process(request.topic, request.message)
        return {"topic": request.topic.strip(), "response": response}
    except Exception as e:
        import traceback
        error_msg = f"Backend Error: {str(e)}\n\n{traceback.format_exc()}"
        # We return a 200 OK so the UI doesn't throw a JS error, but rather displays the traceback in the chat!
        return {"topic": request.topic.strip(), "response": error_msg}

@app.post("/train/start", tags=["Training"])
async def train_start(request: TopicRequest):
    result = workflow.start_topic(request.topic, request.user_message)
    return result

@app.post("/train/assess", tags=["Training"])
async def train_assess(request: AnswerRequest):
    result = workflow.assess_answer(request.topic, request.student_answer)
    return result
