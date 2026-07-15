from app.services.knowledge_generator import KnowledgeGenerator
from prompt_builder import build_first_turn_prompt, build_topic_intro_prompt, build_prompt
from deepseek_service import generate_response

# Session phases for the onboarding state machine
_PHASE_GREETING = "greeting"       # First ever message — introduce self & ask name
_PHASE_NAME_RECEIVED = "name_received"  # Learner just said their name — intro topic
_PHASE_TEACHING = "teaching"       # Normal Q&A / answer-analysis loop


class Brain:
    """AI Tutor Brain orchestrator.

    Phases
    ------
    GREETING        – First turn. LLM introduces itself and asks for the learner's name.
    NAME_RECEIVED   – Second turn. LLM greets by name, introduces Variables, asks the
                      opening real-life-example question.
    TEACHING        – All subsequent turns. Standard prompt + answer analysis rules.
    """

    def __init__(self, knowledge_generator: KnowledgeGenerator | None = None) -> None:
        self._knowledge_generator = knowledge_generator or KnowledgeGenerator()
        self.history: list[dict] = []
        self._phase: str = _PHASE_GREETING
        self._learner_name: str = ""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def respond(self, topic: str, user_message: str) -> str:
        """Produce a DeepSeek response for the given topic and user message."""
        normalized_topic = topic.strip()
        if not normalized_topic:
            raise ValueError("topic must not be empty")

        normalized_message = user_message.strip()
        if not normalized_message:
            raise ValueError("user_message must not be empty")

        # ── Phase routing ───────────────────────────────────────────────
        if self._phase == _PHASE_GREETING:
            final_prompt = self._first_turn_prompt(normalized_message)
            # After this response, the LLM will ask for the name → advance phase
            self._phase = _PHASE_NAME_RECEIVED

        elif self._phase == _PHASE_NAME_RECEIVED:
            # Treat whatever the learner said as their name (simple heuristic:
            # take the first word that looks like a proper noun, else the whole message)
            self._learner_name = self._extract_name(normalized_message)
            final_prompt = self._topic_intro_prompt(normalized_message)
            self._phase = _PHASE_TEACHING

        else:
            # Normal teaching / answer-analysis turns
            final_prompt = self._teaching_prompt(normalized_topic, normalized_message)

        response = self._call_llm(final_prompt)

        # Save to rolling history (last 5 turns surfaced to LLM)
        self.history.append({"role": "user", "content": normalized_message})
        self.history.append({"role": "assistant", "content": response})

        return response

    def execute_prompt(self, prompt: str) -> str:
        """Send a fully composed prompt directly to DeepSeek."""
        normalized_prompt = prompt.strip()
        if not normalized_prompt:
            raise ValueError("prompt must not be empty")
        return generate_response(normalized_prompt)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _extract_name(self, message: str) -> str:
        """Best-effort extraction of the learner's name from their reply."""
        # Strip common filler phrases (Hinglish / English)
        for filler in ("mera naam", "mera name", "my name is", "i am", "main hoon",
                        "main", "naam", "name", "hai", "hoon", "is", "am", "hii", "hi",
                        "hello", "hey"):
            message = message.lower().replace(filler, " ")
        words = [w.strip(".,!?") for w in message.split() if w.strip(".,!?")]
        # Return the first non-empty word, title-cased
        return words[0].title() if words else "Learner"

    def _first_turn_prompt(self, user_message: str) -> str:
        return build_first_turn_prompt(user_message)

    def _topic_intro_prompt(self, user_message: str) -> str:
        return build_topic_intro_prompt(self._learner_name, user_message)

    def _teaching_prompt(self, topic: str, user_message: str) -> str:
        if topic == "learning_session":
            lesson = (
                "You are leading a continuous voice learning session. "
                "No specific lesson text is pre-loaded. "
                "Teach the user interactively based on their conversation history."
            )
        else:
            lesson = self._knowledge_generator.generate(topic)

        base_prompt = build_prompt(lesson, user_message, learner_name=self._learner_name)

        # Append recent conversation history for context
        history_text = "\n".join(
            f"{msg['role'].capitalize()}: {msg['content']}"
            for msg in self.history[-5:]
        )
        if history_text:
            return f"{base_prompt}\n\n--- PREVIOUS CONVERSATION ---\n{history_text}"
        return base_prompt

    def _call_llm(self, prompt: str) -> str:
        response = generate_response(prompt)
        try:
            import sys
            print("\n\n" + "=" * 40)
            print("LLM RESPONSE RECEIVED:")
            print("=" * 40)
            safe = response.encode(
                sys.stdout.encoding or "utf-8", errors="replace"
            ).decode(sys.stdout.encoding or "utf-8")
            print(safe)
            print("=" * 40 + "\n\n")
        except Exception:
            pass
        return response
