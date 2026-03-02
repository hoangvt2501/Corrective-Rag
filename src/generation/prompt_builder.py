from __future__ import annotations

from pathlib import Path

def build_prompt(question: str, context: str, prompt_path: str = "prompts/generation.txt") -> str:
    template = Path(prompt_path).read_text(encoding="utf-8")
    return template.format(question=question, context=context)
