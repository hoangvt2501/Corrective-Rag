from __future__ import annotations

from typing import List, Dict

from src.config import settings
from src.ingestion.embedder import Embedder
from src.retrieval.milvus_client import MilvusClient


class Retriever:
    """
    Nhận query string từ user
    → Embed query
    → Search Milvus
    → Trả về top-K chunks liên quan nhất
    """

    def __init__(self, collection_name: str = None):
        self.embedder = Embedder()
        self.milvus   = MilvusClient(collection_name=collection_name)

    def retrieve(self, query: str, top_k: int = None) -> List[Dict]:
        top_k = top_k or settings.top_k

        print(f"\n[*] Retrieving: '{query[:60]}' | top_k={top_k}")

        query_embedding = self.embedder.embed_query(query)
        results         = self.milvus.search(query_embedding, top_k=top_k)

        enriched = []
        for r in results:
            enriched.append({
                "content":       r["parent_content"],  # parent → LLM đọc
                "child_content": r["content"],          # child → debug
                "source":        r["source"],
                "chunk_index":   r["chunk_index"],
                "parent_id":     r["parent_id"],
                "score":         r["score"],
            })

        print(f"  Found {len(enriched)} results:")
        for i, r in enumerate(enriched):
            src = r["source"].split("/")[-1].split("\\")[-1]
            print(f"    [{i+1}] score={r['score']} | parent_id={r['parent_id']} | child: '{r['child_content'][:50]}...'")

        return enriched