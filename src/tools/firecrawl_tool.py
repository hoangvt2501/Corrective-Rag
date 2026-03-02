from __future__ import annotations

from typing import List, Dict

from firecrawl import Firecrawl

from src.config import settings


class FirecrawlTool:
    """
    Web search fallback — kích hoạt khi RelevanceChecker
    phát hiện context từ Milvus không đủ relevant.
    """

    def __init__(self):
        if not settings.firecrawl_api_key:
            raise ValueError("FIRECRAWL_API_KEY chưa set trong .env")
        self._client = Firecrawl(api_key=settings.firecrawl_api_key)

    def search(self, query: str) -> List[Dict]:
        """
        Search web và trả về contexts cùng format với Milvus chunks.
        """
        print(f"\n[*] Web search: '{query[:70]}'")

        try:
            response = self._client.search(
                query=query,
                limit=settings.max_web_results,
            )

            # v2: response.web là List[SearchResultWeb]
            raw_results = response.web or []

            contexts = []
            for r in raw_results:
                # SearchResultWeb có: url, title, description
                # description là text tốt nhất hiện có 
                content = (r.description or "").strip()

                if not content:
                    continue

                contexts.append({
                    "content":     content[:3000],
                    "source":      r.url or "web",
                    "title":       r.title or "",
                    "score":       1.0,
                    "chunk_index": -1,   # -1 = từ web
                    "is_web":      True,
                })

            print(f"  Found {len(contexts)} web result(s):")
            for i, ctx in enumerate(contexts):
                print(f"    [{i+1}] {ctx['title'][:60]}")
                print(f"         {ctx['source'][:70]}")

            return contexts

        except Exception as e:
            print(f"  [!] Web search lỗi: {e}")
            return []