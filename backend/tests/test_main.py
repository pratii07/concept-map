from fastapi.testclient import TestClient
from unittest.mock import patch

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

@patch("app.main.knowledge_manager")
def test_get_topic_existing(mock_km):
    mock_km.get_topic.return_value = "This is a cached lesson."
    response = client.get("/topic?topic=math")
    assert response.status_code == 200
    assert response.json() == {"topic": "math", "lesson": "This is a cached lesson."}

@patch("app.main.knowledge_manager")
@patch("app.main.generate_response")
def test_get_topic_new(mock_generate, mock_km):
    mock_km.get_topic.return_value = None
    mock_generate.return_value = "This is a new LLM lesson."
    response = client.get("/topic?topic=science")
    assert response.status_code == 200
    assert response.json() == {"topic": "science", "lesson": "This is a new LLM lesson.", "source": "llm"}

@patch("app.main.brain")
def test_chat_endpoint(mock_brain):
    mock_brain.process.return_value = "Mock response"
    response = client.post("/chat", json={"topic": "math", "message": "hello"})
    assert response.status_code == 200
    assert response.json() == {"topic": "math", "response": "Mock response"}

@patch("app.main.workflow")
def test_train_start(mock_workflow):
    mock_workflow.start_topic.return_value = {"topic": "math", "lesson": "Lesson 1"}
    response = client.post("/train/start", json={"topic": "math", "user_message": "start"})
    assert response.status_code == 200
    assert response.json() == {"topic": "math", "lesson": "Lesson 1"}

@patch("app.main.workflow")
def test_train_assess(mock_workflow):
    mock_workflow.assess_answer.return_value = {"assessment": "Good"}
    response = client.post("/train/assess", json={"topic": "math", "student_answer": "4"})
    assert response.status_code == 200
    assert response.json() == {"assessment": "Good"}
