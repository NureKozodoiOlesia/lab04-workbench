"""Виклик Gemini з повторами. Використовують агент і базова лінія."""

import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from .budget import CallBudget

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
RETRY_CODES = (429, 500, 503, 504)

_client: genai.Client | None = None


def get_client() -> genai.Client:
    # клієнт створюється при першому виклику, тому тестам ключ не потрібен
    global _client
    if _client is None:
        _client = genai.Client()
    return _client


def generate(
    contents: str,
    budget: CallBudget,
    config: types.GenerateContentConfig | None = None,
):
    delay = 5
    for attempt in range(4):
        budget.spend()
        try:
            response = get_client().models.generate_content(
                model=MODEL, contents=contents, config=config
            )
            usage = response.usage_metadata
            budget.tokens += (usage and usage.total_token_count) or 0
            return response
        except errors.APIError as exc:
            if exc.code not in RETRY_CODES or attempt == 3:
                raise
            print(f" API {exc.code}, повтор через {delay} с")
            time.sleep(delay)
            delay *= 2
