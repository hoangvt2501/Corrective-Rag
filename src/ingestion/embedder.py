from __future__ import annotations

import time
from typing import List

from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.config import settings
from src.utils.key_manager import KeyManager


class Embedder:
    """
    Embed chunks + query với Gemini.
    Dùng KeyManager để tự động xoay key khi bị rate limit.
    """

    BATCH_SIZE = 10  # số chunks mỗi lần gọi API

    def __init__(self):
        self._key_manager = KeyManager.for_embedding()

    # ── Public API ───────────────────────────────────────────

    def embed_chunks(self, chunks: List[Document]) -> List[List[float]]:
        """Embed toàn bộ chunks theo batch."""
        texts         = [c.page_content for c in chunks]
        total         = len(texts)
        total_batches = (total + self.BATCH_SIZE - 1) // self.BATCH_SIZE
        all_embeddings: List[List[float]] = []

        print(f"  Embedding {total} chunks | batch={self.BATCH_SIZE} | "
              f"{self._key_manager.available_count()}/{len(self._key_manager._keys)} keys available...")

        for i in range(0, total, self.BATCH_SIZE):
            batch     = texts[i : i + self.BATCH_SIZE]
            batch_num = i // self.BATCH_SIZE + 1

            print(f"    Batch {batch_num}/{total_batches} ({len(batch)} chunks)...",
                  end=" ", flush=True)

            embeddings = self._embed_with_retry(
                batch,
                task_type=settings.embedding_task_chunking,
            )
            all_embeddings.extend(embeddings)
            print("OK")

        print(f"  Done: {len(all_embeddings)} embeddings | "
              f"dim={len(all_embeddings[0]) if all_embeddings else 0}")
        return all_embeddings

    def embed_query(self, query: str) -> List[float]:
        """Embed 1 query string cho retrieval."""
        return self._embed_with_retry(
            [query],
            task_type=settings.embedding_task_query,
        )[0]

    # ── Internal ─────────────────────────────────────────────

    def _embed_with_retry(
        self,
        texts: List[str],
        task_type: str,
    ) -> List[List[float]]:
        """Gọi API — tự động đổi key nếu bị 429."""
        while True:
            key = self._key_manager.get_available_key()
            try:
                model = GoogleGenerativeAIEmbeddings(
                    model=settings.embedding_model,
                    task_type=task_type,
                    google_api_key=key,
                )
                return model.embed_documents(texts)

            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    self._key_manager.mark_rate_limited(key)
                    # Loop lại → KeyManager tự tìm key tiếp
                else:
                    raise