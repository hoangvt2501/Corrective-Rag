from __future__ import annotations

from collections import deque
from typing import List, Dict

from src.config import settings
from src.utils.key_manager import KeyManager
from src.utils.llm_client import call_llm

# ── Prompt template ──────────────────────────────────────────

SYSTEM_PROMPT = """Bạn là trợ lý AI hữu ích, trả lời dựa trên CONTEXT được cung cấp.

Nguyên tắc:
- Chỉ trả lời dựa trên CONTEXT bên dưới
- Nếu CONTEXT không đủ thông tin, hãy nói rõ và trả lời theo hiểu biết chung
- Trích dẫn nguồn khi có thể (tên file hoặc URL)
- Trả lời ngắn gọn, súc tích, đúng trọng tâm"""

PROMPT_TEMPLATE = """{system}

─── CONTEXT ───────────────────────────────────────
{context}
───────────────────────────────────────────────────

{history}HỎI: {query}
TRẢ LỜI:"""

HISTORY_TEMPLATE = "─── LỊCH SỬ HỘI THOẠI ({n} câu gần nhất) ───\n{turns}\n───────────────────────────────────────────────────\n\n"


class Generator:
    """
    Build prompt + gọi LLM sinh câu trả lời.
    Lưu sliding window 5 câu hỏi-đáp gần nhất.

    Mỗi "turn" = 1 cặp (câu hỏi, câu trả lời)
    Lưu tối đa WINDOW_SIZE turns → tối đa 5 cặp
    """

    WINDOW_SIZE = 5  # số câu hỏi-đáp giữ lại

    def __init__(self):
        self._key_manager = KeyManager.for_llm()
        # deque tự động xóa phần tử cũ khi vượt maxlen
        self._history: deque[Dict] = deque(maxlen=self.WINDOW_SIZE)

    # ── Public API ───────────────────────────────────────────

    def generate(self, query: str, aggregated_context: Dict, no_document: bool = False) -> str:
        """
        Sinh câu trả lời từ query + context + lịch sử hội thoại.
        """
        prompt   = self._build_prompt(query, aggregated_context["text"])
        response = self._call_llm_with_retry(prompt)

        # Lưu vào lịch sử
        self._history.append({
            "query":    query,
            "response": response,
        })

        return response

    def clear_history(self):
        """Xóa lịch sử hội thoại — gọi khi user bắt đầu topic mới."""
        self._history.clear()
        print("  [*] Lịch sử hội thoại đã được xóa")

    def history_summary(self) -> str:
        """Tóm tắt lịch sử đang lưu — dùng để debug."""
        if not self._history:
            return "Chưa có lịch sử"
        lines = [
            f"  [{i+1}] Q: {t['query'][:50]}..."
            for i, t in enumerate(self._history)
        ]
        return "\n".join(lines)

    # ── Internal ─────────────────────────────────────────────

    def _build_prompt(self, query: str, context_text: str) -> str:
        """Ghép system prompt + context + history + query."""
        history_block = self._format_history()

        return PROMPT_TEMPLATE.format(
            system=SYSTEM_PROMPT,
            context=context_text or "Không có context.",
            history=history_block,
            query=query,
        )

    def _format_history(self) -> str:
        """Format sliding window thành string cho prompt."""
        if not self._history:
            return ""

        turns = "\n".join(
            f"User: {t['query']}\nBot:  {t['response'][:300]}"
            + ("..." if len(t["response"]) > 300 else "")
            for t in self._history
        )

        return HISTORY_TEMPLATE.format(
            n=len(self._history),
            turns=turns,
        )

    def _call_llm_with_retry(self, prompt: str) -> str:
        """Gọi LLM với KeyManager — tự đổi key nếu bị 429."""
        return call_llm(
            prompt            = prompt,
            key_manager       = self._key_manager,
            temperature       = 0.2,
            max_output_tokens = 1024,
        )