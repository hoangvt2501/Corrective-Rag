from __future__ import annotations

from pathlib import Path
from typing import List

from langchain_core.documents import Document

from src.ingestion.chunker import OptimizedSemanticChunker
from src.ingestion.embedder import Embedder
from src.retrieval.milvus_client import MilvusClient


class IngestionPipeline:
    """
    Kết nối toàn bộ ingestion flow:
    File → Parent-Child Chunker → Embedder → Milvus

    collection_name: truyền vào để phân tách session
    """

    def __init__(self, collection_name: str = None):
        print("[*] Khởi tạo IngestionPipeline...")
        self.chunker = OptimizedSemanticChunker()
        self.embedder = Embedder()
        self.milvus   = MilvusClient(collection_name=collection_name)
        print("[OK] Pipeline sẵn sàng\n")

    # ── Public API ───────────────────────────────────────────

    def ingest_file(self, file_path: str) -> int:
        """Ingest 1 file vào Milvus. Trả về số chunks đã insert."""
        print(f"{'='*50}")
        print(f"[INGEST] {Path(file_path).name}")
        print(f"{'='*50}")

        # 1. Parent-Child chunking
        chunks = self.chunker.chunk_file_parent_child(file_path)
        if not chunks:
            print(f"  [!] Không có chunks — bỏ qua")
            return 0

        # 2. Embed child content
        print(f"\n  Embedding {len(chunks)} child chunks...")
        embeddings = self.embedder.embed_chunks(chunks)

        # 3. Insert vào Milvus
        print(f"\n  Inserting vào Milvus...")
        count = self.milvus.insert(
            contents        = [c.page_content               for c in chunks],
            sources         = [c.metadata["source"]         for c in chunks],
            chunk_indices   = [c.metadata["chunk_index"]    for c in chunks],
            embeddings      = embeddings,
            parent_ids      = [c.metadata["parent_id"]      for c in chunks],
            parent_contents = [c.metadata["parent_content"] for c in chunks],
        )

        print(f"\n  [OK] {Path(file_path).name}: {count} chunks inserted")
        print(f"  Total trong Milvus: {self.milvus.count()} records\n")
        return count

    def ingest_directory(self, dir_path: str) -> int:
        """Ingest toàn bộ files trong thư mục."""
        supported = {".pdf", ".txt", ".md", ".html", ".htm"}
        files = [f for f in Path(dir_path).iterdir() if f.suffix.lower() in supported]

        if not files:
            print(f"[!] Không tìm thấy file hỗ trợ trong {dir_path}")
            return 0

        print(f"[*] Tìm thấy {len(files)} file(s)\n")
        total  = 0
        failed = []

        for file in files:
            try:
                total += self.ingest_file(str(file))
            except Exception as e:
                print(f"  [!] Lỗi: {file.name}: {e}")
                failed.append(file.name)

        print(f"{'='*50}")
        print(f"[DONE] {total} chunks từ {len(files)-len(failed)} file(s)")
        if failed:
            print(f"  Lỗi: {failed}")
        print(f"{'='*50}")
        return total