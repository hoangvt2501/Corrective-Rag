from __future__ import annotations

from typing import List, Dict

from pymilvus import (
    connections,
    Collection,
    CollectionSchema,
    FieldSchema,
    DataType,
    utility,
)

from src.config import settings


class MilvusClient:
    """
    Quản lý toàn bộ tương tác với Milvus.
    Hỗ trợ dynamic collection_name để phân tách session.
    """

    def __init__(self, collection_name: str = None):
        self._collection_name = collection_name or settings.collection_name
        self._connect()
        self.collection = self._get_or_create_collection()

    # ── Kết nối ──────────────────────────────────────────────

    def _connect(self):
        connections.connect(
            alias="default",
            host=settings.milvus_host,
            port=settings.milvus_port,
        )
        print(f"  Milvus connected: {settings.milvus_host}:{settings.milvus_port}")

    # ── Collection ───────────────────────────────────────────

    def _get_or_create_collection(self) -> Collection:
        if utility.has_collection(self._collection_name):
            print(f"  Collection '{self._collection_name}' đã tồn tại — dùng lại")
            col = Collection(self._collection_name)
            col.load()
            return col

        print(f"  Tạo collection mới: '{self._collection_name}'")
        return self._create_collection()

    def _create_collection(self) -> Collection:
        fields = [
            FieldSchema(name="id",              dtype=DataType.INT64,         is_primary=True, auto_id=True),
            FieldSchema(name="content",         dtype=DataType.VARCHAR,       max_length=4096),
            FieldSchema(name="source",          dtype=DataType.VARCHAR,       max_length=512),
            FieldSchema(name="chunk_index",     dtype=DataType.INT64),
            FieldSchema(name="parent_id",       dtype=DataType.INT64),
            FieldSchema(name="parent_content",  dtype=DataType.VARCHAR,       max_length=8192),
            FieldSchema(name="embedding",       dtype=DataType.FLOAT_VECTOR,  dim=settings.embedding_dim),
        ]

        schema = CollectionSchema(fields=fields, description="Corrective RAG collection")
        col    = Collection(name=self._collection_name, schema=schema)

        col.create_index(
            field_name="embedding",
            index_params={
                "metric_type": "COSINE",
                "index_type":  "HNSW",
                "params":      {"M": 16, "efConstruction": 200},
            },
        )
        col.load()
        print(f"  Collection + HNSW index tạo thành công")
        return col

    # ── Insert ───────────────────────────────────────────────

    def insert(
        self,
        contents:        List[str],
        sources:         List[str],
        chunk_indices:   List[int],
        embeddings:      List[List[float]],
        parent_ids:      List[int],
        parent_contents: List[str],
    ) -> int:
        data = [contents, sources, chunk_indices, parent_ids, parent_contents, embeddings]
        result = self.collection.insert(data)
        self.collection.flush()
        count = len(result.primary_keys)
        print(f"  Inserted {count} records vào Milvus")
        return count

    # ── Search ───────────────────────────────────────────────

    def search(self, query_embedding: List[float], top_k: int = None) -> List[Dict]:
        top_k = top_k or settings.top_k

        results = self.collection.search(
            data=[query_embedding],
            anns_field="embedding",
            param={"metric_type": "COSINE", "params": {"ef": 64}},
            limit=top_k,
            output_fields=["content", "source", "chunk_index", "parent_id", "parent_content"],
        )

        return [
            {
                "content":        hit.entity.get("content"),
                "source":         hit.entity.get("source"),
                "chunk_index":    hit.entity.get("chunk_index"),
                "parent_id":      hit.entity.get("parent_id"),
                "parent_content": hit.entity.get("parent_content"),
                "score":          round(hit.score, 4),
            }
            for hit in results[0]
        ]

    # ── Utils ────────────────────────────────────────────────

    def count(self) -> int:
        return self.collection.num_entities

    def drop(self):
        if utility.has_collection(self._collection_name):
            utility.drop_collection(self._collection_name)
            print(f"  Đã xóa collection '{self._collection_name}'")

    @staticmethod
    def drop_by_name(name: str):
        """Xóa collection theo tên — dùng khi upload mới."""
        if utility.has_collection(name):
            utility.drop_collection(name)
            print(f"  Đã xóa collection '{name}'")