"""Groq API client wrapper and error-safe healthcare chat service."""

import os
from pathlib import Path

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    RateLimitError,
)

from services.ai_config import (
    GROQ_DEFAULT_MODEL,
    GROQ_MAX_TOKENS,
    GROQ_TEMPERATURE,
    GROQ_TIMEOUT_SECONDS,
    HEALTHCARE_CHAT_SYSTEM_PROMPT,
    MAX_CONTEXT_MESSAGES,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

_PLACEHOLDER_KEYS = {"", "your_groq_api_key_here", "your-api-key-here"}


def get_groq_api_key(env_path: Path | None = ENV_PATH) -> str | None:
    """Load GROQ_API_KEY from the root .env file or environment without exposing it."""
    if env_path is not None and env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)

    key = os.getenv("GROQ_API_KEY", "").strip()
    if key in _PLACEHOLDER_KEYS:
        return None
    return key


def is_groq_configured(env_path: Path | None = ENV_PATH) -> bool:
    """Return True if a non-placeholder GROQ_API_KEY is available."""
    return get_groq_api_key(env_path=env_path) is not None


def build_chat_messages(
    user_message: str,
    history: list[dict] | None = None,
    max_history: int = MAX_CONTEXT_MESSAGES,
) -> list[dict]:
    """Build the system prompt, recent conversation history, and latest user prompt."""
    messages = [{"role": "system", "content": HEALTHCARE_CHAT_SYSTEM_PROMPT}]

    if history:
        recent_turns = history[-max_history:] if max_history > 0 else []
        for turn in recent_turns:
            role = turn.get("role")
            content = (turn.get("message") or turn.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_message.strip()})
    return messages


def execute_groq_chat(
    messages: list[dict],
    model: str = GROQ_DEFAULT_MODEL,
    api_key: str | None = None,
    client_cls: type | None = None,
    empty_error: str = "Groq returned an empty response. Please try rephrasing your question.",
) -> dict:
    """Execute a Groq chat completion with shared key resolution and safe error handling."""
    resolved_key = get_groq_api_key() if api_key is None else api_key.strip()
    if not resolved_key or resolved_key in _PLACEHOLDER_KEYS:
        return {
            "ok": False,
            "reply": "",
            "error": (
                "GROQ_API_KEY is missing or not configured. Please add your key to "
                "the root .env file and restart the application."
            ),
            "model": model,
        }

    resolved_client_cls = client_cls or Groq
    try:
        client = resolved_client_cls(api_key=resolved_key, timeout=GROQ_TIMEOUT_SECONDS)
        completion = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=GROQ_TEMPERATURE,
            max_tokens=GROQ_MAX_TOKENS,
        )
        reply_text = (completion.choices[0].message.content or "").strip()
        if not reply_text:
            return {
                "ok": False,
                "reply": "",
                "error": empty_error,
                "model": model,
            }
        return {
            "ok": True,
            "reply": reply_text,
            "error": None,
            "model": model,
        }
    except AuthenticationError:
        return {
            "ok": False,
            "reply": "",
            "error": (
                "Groq authentication failed (invalid API key). "
                "Please verify GROQ_API_KEY in your .env file."
            ),
            "model": model,
        }
    except RateLimitError:
        return {
            "ok": False,
            "reply": "",
            "error": "Groq API rate limit reached. Please wait a few seconds and try again.",
            "model": model,
        }
    except APITimeoutError:
        return {
            "ok": False,
            "reply": "",
            "error": "The request to Groq timed out. Please check your connection and try again.",
            "model": model,
        }
    except APIConnectionError:
        return {
            "ok": False,
            "reply": "",
            "error": "Network error: unable to reach Groq AI. Please check your internet connection.",
            "model": model,
        }
    except APIStatusError as exc:
        return {
            "ok": False,
            "reply": "",
            "error": f"Groq API error (HTTP {exc.status_code}). Please try again shortly.",
            "model": model,
        }
    except Exception:
        return {
            "ok": False,
            "reply": "",
            "error": "An unexpected error occurred while contacting Groq AI. Please try again.",
            "model": model,
        }


def generate_healthcare_chat_response(
    user_message: str,
    history: list[dict] | None = None,
    model: str = GROQ_DEFAULT_MODEL,
    api_key: str | None = None,
) -> dict:
    """Send a healthcare question + conversation context to Groq and return a structured result."""
    clean_input = user_message.strip()
    if not clean_input:
        return {
            "ok": False,
            "reply": "",
            "error": "Please enter a health question before sending.",
            "model": model,
        }

    messages = build_chat_messages(clean_input, history=history)
    return execute_groq_chat(messages=messages, model=model, api_key=api_key)
