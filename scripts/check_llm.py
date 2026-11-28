"""Check provider credentials and model availability without sending a prompt."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from openai import OpenAI

from config import get_settings


def main() -> int:
    settings = get_settings()
    provider = settings.llm_provider.lower()
    choices = {
        "xai": (settings.xai_api_key, settings.xai_base_url, settings.xai_model),
        "openai": (settings.openai_api_key, settings.openai_base_url or None, settings.openai_model),
        "openai-compatible": (settings.compatible_api_key, settings.compatible_base_url,
                              settings.compatible_model),
        "ollama": (settings.ollama_api_key or "ollama", settings.ollama_base_url, settings.ollama_model),
    }
    if provider not in choices:
        raise SystemExit("LLM_PROVIDER must be xai, openai, openai-compatible, or ollama")
    key, base_url, model = choices[provider]
    if not key or not model or (provider == "openai-compatible" and not base_url):
        raise SystemExit(f"Configure the key, model, and (if needed) base URL for {provider} in .env")
    client = OpenAI(api_key=key, base_url=base_url)
    available = {item.id for item in client.models.list().data}
    if model not in available:
        print(f"Authenticated to {provider}; configured model '{model}' is not in the available model list.")
        print("Available model IDs:", ", ".join(sorted(available)))
        return 1
    print(f"Authenticated to {provider}; configured model '{model}' is available.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

