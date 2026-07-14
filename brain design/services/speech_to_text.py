from faster_whisper import WhisperModel


_model = WhisperModel("base", device="cpu", compute_type="int8")


def transcribe_audio(file_path: str) -> str:
    segments, info = _model.transcribe(
    file_path,
    vad_filter=True,
    condition_on_previous_text=False
)

    print(f"Detected language: {info.language}")

    transcript = []

    for i, segment in enumerate(segments):
        print(
            f"Segment {i}: "
            f"[{segment.start:.2f}s - {segment.end:.2f}s] "
            f"{segment.text}"
        )
        transcript.append(segment.text.strip())

    return " ".join(transcript)