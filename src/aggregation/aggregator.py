from __future__ import annotations

from pathlib import Path
from typing import List, Dict, Tuple


class ContextAggregator:
    """
    Merge context từ 2 nguồn:
    - Milvus vector DB (relevant chunks)
    - Firecrawl web search (web contexts)

    Output: 1 string context sạch để đưa vào prompt LLM
    """

    MAX_TOTAL_CHARS = 12_000

    def merge(
        self,
        relevant_contexts: List[Dict],
        web_contexts: List[Dict] = None,
    ) -> Dict:
        """
        Merge + dedup + sort theo score → build context string.
        
        """
        web_contexts = web_contexts or []

        # 1. Gộp tất cả contexts
        all_contexts = [
            {**ctx, "type": "vector_db"}
            for ctx in relevant_contexts
        ] + [
            {**ctx, "type": "web"}
            for ctx in web_contexts
        ]

        if not all_contexts:
            return {
                "text":            "",
                "sources":         [],
                "context_count":   0,
                "has_web_context": False,
            }

        # 2. Dedup theo content (so sánh 100 chars đầu)
        unique = self._dedup(all_contexts)

        # 3. Sort: vector_db trước (đã qua relevance check), web sau
        unique.sort(key=lambda x: (
            0 if x["type"] == "vector_db" else 1,  # vector_db ưu tiên
            -x.get("score", 0),                     # score cao hơn lên trước
        ))

        # 4. Build text, respect MAX_TOTAL_CHARS
        text, used = self._build_text(unique)

        sources = list(dict.fromkeys(
            self._format_source(ctx["source"])
            for ctx in used
        ))

        print(f"\n[*] Aggregated: {len(used)} contexts "
              f"({sum(1 for c in used if c['type'] == 'vector_db')} DB "
              f"+ {sum(1 for c in used if c['type'] == 'web')} web) "
              f"| {len(text)} chars")

        return {
            "text":            text,
            "sources":         sources,
            "context_count":   len(used),
            "has_web_context": any(c["type"] == "web" for c in used),
        }

    # ── Internal ─────────────────────────────────────────────

    def _dedup(self, contexts: List[Dict]) -> List[Dict]:
        """Dedup theo parent_id nếu có, fallback về 100 chars đầu."""
        seen   = set()
        unique = []
        for ctx in contexts:
            # Ưu tiên dedup theo parent_id (Parent-Child chunking)
            key = str(ctx.get("parent_id", "")) + ctx["source"] if ctx.get("parent_id") is not None \
                else ctx["content"][:100].strip().lower()
            if key not in seen:
                seen.add(key)
                unique.append(ctx)
        return unique

    def _build_text(
        self,
        contexts: List[Dict],
    ) -> Tuple[str, List[Dict]]:
        """
        Ghép context thành string, cắt khi vượt MAX_TOTAL_CHARS.
        Trả về (text, danh sách contexts đã dùng).
        """
        parts      = []
        used       = []
        total_chars = 0

        for i, ctx in enumerate(contexts):
            source  = self._format_source(ctx["source"])
            ctype   = "📄 Vector DB" if ctx["type"] == "vector_db" else "🌐 Web"
            content = ctx["content"].strip()

            entry = (
                f"[Context {i+1} | {ctype} | {source}]\n"
                f"{content}"
            )

            if total_chars + len(entry) > self.MAX_TOTAL_CHARS:
                break

            parts.append(entry)
            used.append(ctx)
            total_chars += len(entry)

        return "\n\n---\n\n".join(parts), used

    @staticmethod
    def _format_source(source: str) -> str:
        """Rút gọn source path cho dễ đọc."""
        if source.startswith("http"):
            return source
        # Windows/Unix path → chỉ lấy tên file
        return Path(source).name