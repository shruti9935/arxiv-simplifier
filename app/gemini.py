"""Ask Gemini, moving to the next model when one is busy or over its limit."""
import logging
import os
import time

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

log = logging.getLogger(__name__)

# Tried in this order. Google counts limits per model, so the next one can still have room.
# Flash-Lite is first because it answered in 2-5 seconds when the larger free models took 45-90.
DEFAULT_MODELS = "gemini-3.5-flash-lite,gemini-4-hydrogen,gemini-3.6-flash,gemini-3.8-flash"
SECONDS_PER_MODEL = 60
SECONDS_IN_TOTAL = 150
REST_SECONDS = 60  # a limited, overloaded or slow model goes to the back of the list for a minute

_resting_until: dict[str, float] = {}


class ExplainError(Exception):
    """A problem with a message that is safe to show to the user."""


def connect() -> genai.Client:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise ExplainError("No Gemini API key is set up yet.")
    # Retry a short overload. Limits (429) and timeouts are not retried: the next model is faster.
    retry = types.HttpRetryOptions(attempts=3, initial_delay=1, http_status_codes=[500, 502, 503, 504])
    return genai.Client(api_key=key, http_options=types.HttpOptions(retry_options=retry))


def models_to_try() -> list[str]:
    names = os.environ.get("GEMINI_MODELS") or DEFAULT_MODELS
    models = [name.strip() for name in names.split(",") if name.strip()]
    now = time.monotonic()
    return sorted(models, key=lambda name: _resting_until.get(name, 0) > now)  # keeps the order otherwise


def ask(client, system: str, prompt: str, schema: type[BaseModel]) -> tuple[BaseModel, str]:
    """Return (answer, model that wrote it) from the first model that gives a complete answer."""
    limited = []
    models = models_to_try()
    deadline = time.monotonic() + SECONDS_IN_TOTAL
    for model in models:
        seconds_left = deadline - time.monotonic()
        if seconds_left < 5:
            break
        try:
            reply = client.interactions.create(
                model=model,
                system_instruction=system,
                input=prompt,
                response_format={"type": "text", "mime_type": "application/json",
                                 "schema": schema.model_json_schema()},
                generation_config={"thinking_level": "low"},  # enough for explaining, and faster
                store=False,
                timeout=min(SECONDS_PER_MODEL, seconds_left),
            )
            if reply.status != "completed":
                log.warning("%s stopped early (%s), trying the next model", model, reply.status)
                continue
            return schema.model_validate_json(reply.output_text), model
        except ValidationError:
            log.warning("%s gave an incomplete answer, trying the next model", model)
        except Exception as error:  # the library's error classes are private, so read the status code
            code = getattr(error, "status_code", None)
            if code == 401 or "API key not valid" in str(error):
                raise ExplainError("The Gemini API key is not valid.") from error
            if code == 429:
                limited.append(model)
            if code is None or code == 429 or code >= 500:  # None is a timeout or lost connection
                _resting_until[model] = time.monotonic() + REST_SECONDS
            log.warning("%s failed (%s %s), trying the next model", model, code, type(error).__name__)
    if models and len(limited) == len(models):
        raise ExplainError("Every Gemini model is at its limit right now. Try again in a minute.")
    raise ExplainError("Gemini could not explain this paper right now. Try again in a minute.")
