import ollama

from app.core.config import OLLAMA_MODEL


def generate_response(prompt: str) -> str:
    """Send a prompt to the local Ollama model and return its response."""

    response = ollama.chat(
        model=OLLAMA_MODEL,
        messages=[
            {"role": "user", "content": prompt},
        ],
        options={"temperature": 0},
    )

    return response.message.content or ""
