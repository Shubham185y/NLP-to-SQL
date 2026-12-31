from openai import APIStatusError, OpenAI

from app.core.config import (
    FREE_AI_API_KEY,
    FREE_AI_BASE_URL,
    FREE_AI_MODEL,
)

if not FREE_AI_API_KEY:
    raise ValueError("FREE_AI_API_KEY is missing from the .env file.")

client = OpenAI(
    api_key=FREE_AI_API_KEY,
    base_url=FREE_AI_BASE_URL,
)


def generate_response(prompt: str) -> str:
    """Send a prompt to Free.ai and return its response."""

    try:
        response = client.chat.completions.create(
            model=FREE_AI_MODEL,
            messages=[
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )

        return response.choices[0].message.content or ""

    except APIStatusError as error:
        request_id = getattr(error, "request_id", None)

        details = f"HTTP status: {error.status_code}"

        if request_id:
            details += f", request ID: {request_id}"

        raise RuntimeError(
            f"Free.ai API request failed ({details}): {error}"
        ) from error
