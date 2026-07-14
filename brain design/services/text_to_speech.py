import pyttsx3
from pathlib import Path


_engine = pyttsx3.init()
_engine.setProperty("rate", 150)  # Speech speed (words per minute)


def text_to_speech(text: str) -> str:
    """Convert text to speech and save as MP3. Return the file path."""
    output_dir = Path("outputs")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "response.mp3"
    
    _engine.save_to_file(text, str(output_file))
    _engine.runAndWait()
    
    return str(output_file)
