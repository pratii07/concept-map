import os
from pathlib import Path

import requests
from dotenv import load_dotenv


def _load_environment() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if env_path.exists():
        try:
            load_dotenv(dotenv_path=env_path, override=False)
        except Exception:
            pass


_load_environment()


def generate_response(prompt: str) -> str:
    """Send a complete prompt string to the DeepSeek API and return raw response text."""
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key or api_key.strip().lower() in {"your_api_key_here", "changeme", "your-key-here"}:
        return "Error: DEEPSEEK_API_KEY is not set or still uses a placeholder value. Add a real key to your .env file."

    model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    api_base = os.getenv("DEEPSEEK_API_BASE") or os.getenv("DEEPSEEK_API_BASE_URL")
    if api_base:
        api_base_url = api_base.rstrip("/") + "/v1/chat/completions"
    else:
        api_base_url = "https://api.deepseek.com/v1/chat/completions"

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "temperature": 0,
        "max_tokens": 500,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(api_base_url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
    except requests.RequestException as exc:
        return f"Error: DeepSeek API request failed: {exc}"

    try:
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, ValueError):
        return "Error: DeepSeek API returned an unexpected response format"
