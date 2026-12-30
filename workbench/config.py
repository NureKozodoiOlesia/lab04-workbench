import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def demo_mode() -> bool:
    return os.getenv("DEMO") == "1"


def missing_settings() -> list[str]:
    """Чого бракує в .env для справжнього режиму."""
    if demo_mode():
        return []
    missing = [n for n in ("GEMINI_API_KEY", "OBSIDIAN_VAULT") if not os.getenv(n)]
    vault = os.getenv("OBSIDIAN_VAULT")
    if vault and not Path(vault).is_dir():
        missing.append("OBSIDIAN_VAULT (такої теки немає)")
    return missing


RUN_LIMIT = int(os.getenv("RUN_LIMIT", "10"))
PRICE_INPUT = float(os.getenv("PRICE_INPUT", "0"))  # USD за 1 млн токенів
PRICE_OUTPUT = float(os.getenv("PRICE_OUTPUT", "0"))
