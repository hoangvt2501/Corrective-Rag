from __future__ import annotations

import json
from typing import List, Dict, Tuple

from src.config import settings
from src.utils.key_manager import KeyManager
from src.utils.llm_client import call_llm

# ── Prompt ───────────────────────────────────────────────────

RELEVANCE_PROMPT = """Bạn là hệ thống đánh giá độ liên quan cho RAG.

Cho QUERY và CONTEXT bên dưới, hãy đánh giá context có chứa thông tin hữu ích để trả lời query không.

QUERY: {query}

CONTEXT: {context}

Trả lời CHỈ bằng JSON hợp lệ, KHÔNG giải thích, KHÔNG markdown, KHÔNG thêm bất kỳ text nào khác:
{{
    "is_relevant": true hoặc false,
    "confidence": 0.0 đến 1.0,
    "reason": "tối đa 15 từ tiếng Việt "
}}"""


class RelevanceChecker:
    """
    Dùng Gemini LLM để đánh giá từng chunk.
    Dùng KeyManager để tự động xoay key khi bị rate limit.

    Input:  query + contexts (List[Dict] từ Retriever)
    Output: (relevant_list, irrelevant_list)
    """

    def __init__(self):
        self._key_manager = KeyManager.for_llm()

    # ── Public API ───────────────────────────────────────────

    def evaluate(
        self,
        query: str,
        contexts: List[Dict],
    ) -> Tuple[List[Dict], List[Dict]]:
        """
        Đánh giá toàn bộ contexts.
        Mỗi context được gắn thêm: relevance_score, relevance_reason
        """
        print(f"\n[*] Relevance check: {len(contexts)} chunks...")

        relevant   = []
        irrelevant = []

        for i, ctx in enumerate(contexts):
            content_to_check = ctx["content"]
            result = self._check_single(query, content_to_check)

            ctx["relevance_score"]  = result["confidence"]
            ctx["relevance_reason"] = result["reason"]

            label = "RELEVANT  " if result["is_relevant"] else "IRRELEVANT"
            print(f"  [{i+1}/{len(contexts)}] {label} "
                  f"(score={result['confidence']:.2f}) — "
                  f"{result['reason'][:70]}")

            if result["is_relevant"] and result["confidence"] >= settings.relevance_threshold:
                relevant.append(ctx)
            else:
                irrelevant.append(ctx)

        print(f"\n  ✔ Relevant:   {len(relevant)}")
        print(f"  ✘ Irrelevant: {len(irrelevant)}")
        web_search_needed = len(relevant) == 0
        print(f"  → Web search needed: {web_search_needed}")

        return relevant, irrelevant

    # ── Internal ─────────────────────────────────────────────

    def _check_single(self, query: str, context: str) -> Dict:
        """Gọi LLM đánh giá 1 chunk — tự động đổi key nếu bị 429."""
        prompt = RELEVANCE_PROMPT.format(
            query=query,
            context=context[:1500],
        )

        while True:
            try:
                raw = call_llm(
                    prompt            = prompt,
                    key_manager       = self._key_manager,
                    temperature       = 0,
                    max_output_tokens = 1024,
                )
                return self._parse_response(raw)
            except Exception as e:
                return {"is_relevant": False, "confidence": 0.0, "reason": f"error: {str(e)[:50]}"}

    @staticmethod
    def _parse_response(raw: str) -> Dict:
        """Parse JSON từ LLM response, xử lý cả markdown code block."""
        try:
            raw = raw.strip()
            if "```" in raw:
                raw = raw.split("```")[1]
                if raw.lower().startswith("json"):
                    raw = raw[4:]

            start = raw.find("{")
            end   = raw.rfind("}") + 1
            if start != -1 and end > start:
                raw = raw[start:end]

            return json.loads(raw.strip())
        except (json.JSONDecodeError, Exception) as e:
            print(f"  [PARSE ERROR] raw={repr(raw[:200])} | err={e}")
            return {"is_relevant": False, "confidence": 0.0, "reason": "parse error"}