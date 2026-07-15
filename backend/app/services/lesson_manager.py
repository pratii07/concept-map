from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional


@dataclass
class LessonState:
    current_topic: str
    attempts: int = 0
    understanding_score: float = 0.0
    should_repeat: bool = False
    last_hint: Optional[str] = None
    next_topic: Optional[str] = None


class LessonManager:
    """Track lesson progress, make repeat decisions, and expose lesson state."""

    def __init__(self, topic_sequence: Optional[List[str]] = None) -> None:
        self.topic_sequence: List[str] = self._normalize_topics(topic_sequence or [])
        self._current_index: int = 0
        self._state: LessonState = LessonState(
            current_topic=self.topic_sequence[0] if self.topic_sequence else "",
            next_topic=self._compute_next_topic(0),
        )

    @staticmethod
    def _normalize_topics(topics: List[str]) -> List[str]:
        return [topic.strip() for topic in topics if topic and topic.strip()]

    def _compute_next_topic(self, index: int) -> Optional[str]:
        next_index = index + 1
        if 0 <= next_index < len(self.topic_sequence):
            return self.topic_sequence[next_index]
        return None

    @property
    def current_topic(self) -> str:
        return self._state.current_topic

    def set_topic_sequence(self, topic_sequence: List[str]) -> None:
        """Define the ordered topic path for the lesson flow."""
        self.topic_sequence = self._normalize_topics(topic_sequence)
        self._current_index = 0
        self._state = LessonState(
            current_topic=self.topic_sequence[0] if self.topic_sequence else "",
            next_topic=self._compute_next_topic(0),
        )

    def start_topic(self, topic: str) -> LessonState:
        """Begin or switch to a lesson topic and reset progress for that topic."""
        normalized_topic = topic.strip()
        if not normalized_topic:
            raise ValueError("topic must not be empty")

        if normalized_topic in self.topic_sequence:
            self._current_index = self.topic_sequence.index(normalized_topic)
        else:
            self.topic_sequence.append(normalized_topic)
            self._current_index = len(self.topic_sequence) - 1

        self._state = LessonState(
            current_topic=normalized_topic,
            next_topic=self._compute_next_topic(self._current_index),
        )
        return self._state

    def record_attempt(self, understanding_score: float, hint: Optional[str] = None) -> LessonState:
        """Record a student attempt and update repeat, hint, and next-topic decisions."""
        if understanding_score < 0.0 or understanding_score > 100.0:
            raise ValueError("understanding_score must be between 0 and 100")

        self._state.attempts += 1
        self._state.understanding_score = round(understanding_score, 2)
        self._state.last_hint = hint.strip() if hint and hint.strip() else None
        self._state.should_repeat = self._decide_repeat()
        self._state.next_topic = self._determine_next_topic()
        return self._state

    def _decide_repeat(self) -> bool:
        """Decide whether the current topic should be repeated."""
        if self._state.understanding_score < 60.0:
            return True
        if self._state.attempts < 2 and self._state.understanding_score < 80.0:
            return True
        return False

    def _determine_next_topic(self) -> Optional[str]:
        if self._state.should_repeat:
            return self._state.current_topic
        return self._compute_next_topic(self._current_index)

    def provide_hint(self) -> Optional[str]:
        """Return the most recent hint for the current lesson."""
        return self._state.last_hint

    def advance_topic(self) -> LessonState:
        """Advance to the next topic when repetition is no longer required."""
        if self._state.should_repeat or self._state.next_topic is None:
            return self._state

        self._current_index += 1
        self._state = LessonState(
            current_topic=self.topic_sequence[self._current_index],
            next_topic=self._compute_next_topic(self._current_index),
        )
        return self._state

    def get_lesson_state(self) -> Dict[str, Any]:
        """Return the current lesson state as a plain dictionary."""
        return asdict(self._state)
