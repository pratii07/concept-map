import pytest
from unittest.mock import MagicMock
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from workflow import Workflow

def test_start_topic_validation():
    wf = Workflow(
        brain=MagicMock(),
        assessment_service=MagicMock(),
        lesson_manager=MagicMock(),
        knowledge_generator=MagicMock()
    )
    with pytest.raises(ValueError):
        wf.start_topic("", "message")
    
    with pytest.raises(ValueError):
        wf.start_topic("math", "")

def test_assess_answer_validation():
    wf = Workflow(
        brain=MagicMock(),
        assessment_service=MagicMock(),
        lesson_manager=MagicMock(),
        knowledge_generator=MagicMock()
    )
    with pytest.raises(ValueError):
        wf.assess_answer("", "answer")
    
    with pytest.raises(ValueError):
        wf.assess_answer("math", "")

def test_parse_assessment_valid():
    wf = Workflow(
        brain=MagicMock(),
        assessment_service=MagicMock(),
        lesson_manager=MagicMock(),
        knowledge_generator=MagicMock()
    )
    res = wf._parse_assessment('{"confidence": 85, "hint": "try this"}')
    assert res == {"confidence": 85, "hint": "try this"}

def test_parse_assessment_invalid():
    wf = Workflow(
        brain=MagicMock(),
        assessment_service=MagicMock(),
        lesson_manager=MagicMock(),
        knowledge_generator=MagicMock()
    )
    with pytest.raises(ValueError):
        wf._parse_assessment('invalid json')

def test_extract_confidence():
    wf = Workflow(
        brain=MagicMock(),
        assessment_service=MagicMock(),
        lesson_manager=MagicMock(),
        knowledge_generator=MagicMock()
    )
    assert wf._extract_confidence({"confidence": 90.5}) == 90.5
    assert wf._extract_confidence({"confidence": "80"}) == 80.0
    assert wf._extract_confidence({}) == 0.0
    assert wf._extract_confidence({"confidence": "not-a-num"}) == 0.0
