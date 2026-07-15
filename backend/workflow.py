import json
from typing import Any, Dict, List, Optional

from app.services.knowledge_generator import KnowledgeGenerator
from app.services.lesson_manager import LessonManager
from assessment_service import AssessmentService
from brain import Brain


class Workflow:
    """Orchestrate training flow for topic lessons and student answers."""

    def __init__(
        self,
        brain: Optional[Brain] = None,
        assessment_service: Optional[AssessmentService] = None,
        lesson_manager: Optional[LessonManager] = None,
        knowledge_generator: Optional[KnowledgeGenerator] = None,
        topic_sequence: Optional[List[str]] = None,
    ) -> None:
        self._knowledge_generator = knowledge_generator or KnowledgeGenerator()
        self._brain = brain or Brain(self._knowledge_generator)
        self._assessment_service = assessment_service or AssessmentService()
        self._lesson_manager = lesson_manager or LessonManager()

        if topic_sequence:
            self._lesson_manager.set_topic_sequence(topic_sequence)

    def start_topic(self, topic: str, user_message: str) -> Dict[str, Any]:
        """Start training on a topic and return the mascot's initial explanation."""
        normalized_topic = topic.strip()
        normalized_message = user_message.strip()

        if not normalized_topic:
            raise ValueError("topic must not be empty")
        if not normalized_message:
            raise ValueError("user_message must not be empty")

        self._lesson_manager.start_topic(normalized_topic)
        lesson = self._knowledge_generator.generate(normalized_topic)
        response = self._brain.respond(normalized_topic, normalized_message)

        return {
            "topic": normalized_topic,
            "lesson": lesson,
            "response": response,
            "lesson_state": self._lesson_manager.get_lesson_state(),
        }

    def assess_answer(self, topic: str, student_answer: str) -> Dict[str, Any]:
        """Evaluate the student's answer and update repeat/next-topic state."""
        normalized_topic = topic.strip()
        normalized_answer = student_answer.strip()

        if not normalized_topic:
            raise ValueError("topic must not be empty")
        if not normalized_answer:
            raise ValueError("student_answer must not be empty")

        lesson = self._knowledge_generator.generate(normalized_topic)
        assessment_json = self._assessment_service.assess(lesson, normalized_answer)
        assessment = self._parse_assessment(assessment_json)

        understanding_score = self._extract_confidence(assessment)
        hint = assessment.get("hint")

        self._lesson_manager.record_attempt(understanding_score=understanding_score, hint=hint)
        self._lesson_manager.advance_topic()

        return {
            "topic": normalized_topic,
            "assessment": assessment,
            "lesson_state": self._lesson_manager.get_lesson_state(),
        }

    def _parse_assessment(self, assessment_json: str) -> Dict[str, Any]:
        try:
            parsed = json.loads(assessment_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Unable to parse assessment JSON: {exc}") from exc

        if not isinstance(parsed, dict):
            raise ValueError("Assessment result must be a JSON object")

        return parsed

    @staticmethod
    def _extract_confidence(assessment: Dict[str, Any]) -> float:
        confidence = assessment.get("confidence")
        if confidence is None:
            return 0.0

        try:
            return float(confidence)
        except (TypeError, ValueError):
            return 0.0
