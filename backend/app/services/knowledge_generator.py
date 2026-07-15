from app.services.knowledge_manager import KnowledgeManager
from deepseek_service import generate_response


class KnowledgeGenerator:
    """Generate or retrieve lesson content for a topic using RAG."""

    def __init__(self, knowledge_manager: KnowledgeManager | None = None) -> None:
        self._knowledge_manager = knowledge_manager or KnowledgeManager()

    def generate(self, topic: str) -> str:
        """Return a lesson using retrieval-augmented generation."""
        normalized_topic = topic.strip()
        if not normalized_topic:
            raise ValueError("Topic must not be empty")

        if self._knowledge_manager.topic_exists(normalized_topic):
            stored_lesson = self._knowledge_manager.get_topic(normalized_topic)
            if stored_lesson:
                return stored_lesson

        retrieved_lessons = self._knowledge_manager.search_similar_lessons(normalized_topic)
        context = "\n\n".join(retrieved_lessons) if retrieved_lessons else ""
        prompt = self._build_rag_prompt(normalized_topic, context)
        lesson = generate_response(prompt)

        if lesson is not None:
            self._knowledge_manager.save_topic(normalized_topic, lesson)

        return lesson

    def _build_rag_prompt(self, topic: str, context: str) -> str:
        base_prompt = (
            "You are a friendly educational mascot AI. "
            "Explain the following topic in simple Hinglish as if you are teaching a beginner. "
            "Use a clear analogy and ask exactly one follow-up question at the end. "
            "Do not include any text outside of valid natural language. "
            "Respond purely in text, NEVER IN JSON."
        )

        if context:
            return (
                f"{base_prompt}\n\n"
                f"Use the retrieved lesson context to improve your explanation:\n{context}\n\n"
                f"Topic:\n{topic}"
            )

        return (
            f"{base_prompt}\n\n"
            f"Topic:\n{topic}"
        )
