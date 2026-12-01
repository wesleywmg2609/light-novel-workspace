import os
from dotenv import dotenv_values
from ..config import ROOT


def key():
    return os.environ.get("GEMINI_API_KEY") or dotenv_values(ROOT / ".env", interpolate=False).get("GEMINI_API_KEY")


def create(config, require_model=True):
    from .providers.gemini import Gemini
    if not config["enabled"]:
        raise ValueError("Enable llm.enabled before making Gemini requests")
    if not key():
        raise ValueError("Set GEMINI_API_KEY in .env")
    if require_model and not config["model"]:
        raise ValueError("Select an available Gemini model in config.json")
    return Gemini(key(), config)
