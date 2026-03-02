from __future__ import annotations

from typing import Optional

from google import genai
from google.genai import types

from src.config import settings
from src.utils.key_manager import KeyManager


def call_llm(
    prompt:           str,
    key_manager:      KeyManager,
    temperature:      float = 0.0,
    max_output_tokens: int  = 1024,
    model:            str   = None,
) -> str:
    """
    Gọi Gemini LLM với KeyManager — tự động xoay key khi bị 429.
    """
    model_name = model or settings.llm_model

    while True:
        key = key_manager.get_available_key()
        try:
            client   = genai.Client(api_key=key)
            response = client.models.generate_content(
                model    = model_name,
                contents = prompt,
                config   = types.GenerateContentConfig(
                    temperature        = temperature,
                    max_output_tokens  = max_output_tokens,
                    thinking_config    = types.ThinkingConfig(
                        thinking_budget = 0,  
                    ),
                ),
            )
            return response.text.strip()

        except Exception as e:
            err = str(e)
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                key_manager.mark_rate_limited(key)
            else:
                raise




















