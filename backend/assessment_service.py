from deepseek_service import generate_response


class AssessmentService:
    """Assess a student answer against a lesson using DeepSeek.

    The service accepts lesson context and a student answer, then constructs a
    focused prompt for DeepSeek to evaluate correctness and provide feedback.
    The response is expected as strict JSON with the fields:
      - correct
      - confidence
      - feedback
      - hint
    """

    def assess(self, lesson: str, student_answer: str) -> str:
        """Return a JSON string with assessment results."""
        normalized_lesson = lesson.strip()
        normalized_answer = student_answer.strip()

        if not normalized_lesson:
            raise ValueError("lesson must not be empty")
        if not normalized_answer:
            raise ValueError("student_answer must not be empty")

        prompt = self._build_assessment_prompt(normalized_lesson, normalized_answer)
        return generate_response(prompt)

    def _build_assessment_prompt(self, lesson: str, student_answer: str) -> str:
        return (
            "You are an educational assessment assistant. Do not provide any explanation outside of valid JSON. "
            "Evaluate the student's answer against the lesson content and return only JSON with these keys: "
            "correct, confidence, feedback, hint. "
            "Set correct to true or false. Set confidence to a number between 0 and 100. "
            "Provide a short, constructive feedback message and a helpful hint for improvement. "
            "Do not suggest the next topic, and do not include any extra fields.\n\n"
            f"Lesson:\n{lesson}\n\n"
            f"Student Answer:\n{student_answer}\n\n"
            "Respond with valid JSON only."
        )
