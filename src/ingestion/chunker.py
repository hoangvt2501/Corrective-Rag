from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

import numpy as np
from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
    UnstructuredHTMLLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.config import settings  

# ── File Type Router ─────────────────────────────────────────

LOADER_MAP = {
    ".pdf":  PyPDFLoader,
    ".txt":  TextLoader,
    ".md":   UnstructuredMarkdownLoader,
    ".html": UnstructuredHTMLLoader,
    ".htm":  UnstructuredHTMLLoader,
}


def load_document(file_path: str) -> List[Document]:
    ext = Path(file_path).suffix.lower()
    loader_cls = LOADER_MAP.get(ext)

    if loader_cls is None:
        supported = ", ".join(LOADER_MAP.keys())
        raise ValueError(f"Không hỗ trợ định dạng '{ext}'. Supported: {supported}")

    docs = loader_cls(file_path).load()
    print(f"  Loaded {len(docs)} page(s) từ {Path(file_path).name}")
    return docs


# ── PDF Cleaner ──────────────────────────────────────────────

def clean_pdf_text(text: str) -> str:
    text = re.sub(r"-\n(\w)", r"\1", text)
    text = re.sub(r"^\s*\d+\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ── Semantic Chunker ─────────────────────────────────────────

class OptimizedSemanticChunker:
    """
    Pipeline:
    1. Load file (PDF / txt / md / html)
    2. Clean text
    3. Semantic split theo embedding similarity
    4. Post-process: bỏ chunk ngắn, cắt chunk dài theo câu
    5. Sentence overlap để giữ context biên
    6. Metadata đầy đủ để trace về sau
    """

    def __init__(self):
        self._splitter = self._build_splitter()

    def _build_splitter(self) -> SemanticChunker:
        embeddings = GoogleGenerativeAIEmbeddings(
            model=settings.embedding_model,
            task_type=settings.embedding_task_chunking,
            google_api_key=settings.google_api_key,
        )
        return SemanticChunker(
            embeddings=embeddings,
            breakpoint_threshold_type=settings.chunk_breakpoint_type,
            breakpoint_threshold_amount=settings.chunk_breakpoint_amount,
        )

    # ── Public API ───────────────────────────────────────────

    def chunk_file(self, file_path: str) -> List[Document]:
        print(f"\n[*] Chunking: {Path(file_path).name}")

        raw_docs = load_document(file_path)
        full_text = "\n\n".join(doc.page_content for doc in raw_docs)

        if Path(file_path).suffix.lower() == ".pdf":
            full_text = clean_pdf_text(full_text)

        raw_chunks = self._splitter.create_documents([full_text])
        print(f"  Semantic split -> {len(raw_chunks)} chunks thô")

        processed = self._post_process(raw_chunks, file_path)
        print(f"  Sau post-process -> {len(processed)} chunks hợp lệ")

        self._print_stats(processed)
        return processed

    def chunk_directory(self, dir_path: str) -> List[Document]:
        all_chunks: List[Document] = []
        files = [f for f in Path(dir_path).iterdir() if f.suffix.lower() in LOADER_MAP]

        if not files:
            print(f"[!] Không tìm thấy file hỗ trợ trong {dir_path}")
            return []

        for file in files:
            try:
                all_chunks.extend(self.chunk_file(str(file)))
            except Exception as e:
                print(f"  [!] Bỏ qua {file.name}: {e}")

        print(f"\n[OK] Tổng: {len(all_chunks)} chunks từ {len(files)} file(s)")
        return all_chunks
    
    def chunk_file_parent_child(
        self,
        file_path: str,
        parent_size: int = 2500,
        child_size: int = 500,
        child_overlap: int = 50,
    ) -> List[Document]:
        """
        Parent-Child chunking:
        1. Chia text thành parent chunks 
        2. Mỗi parent → nhiều child chunks 
        3. Mỗi child mang theo parent_id + parent_content trong metadata
        """
        print(f"\n[*] Parent-Child Chunking: {Path(file_path).name}")

        # Load + clean
        raw_docs = load_document(file_path)
        full_text = "\n\n".join(doc.page_content for doc in raw_docs)
        if Path(file_path).suffix.lower() == ".pdf":
            full_text = clean_pdf_text(full_text)

        # Chia parent chunks
        parent_splitter = RecursiveCharacterTextSplitter(
            chunk_size=parent_size,
            chunk_overlap=100,
            separators=["\n\n", "\n", ".", " "],
        )
        parent_texts = parent_splitter.split_text(full_text)
        print(f"  Parent chunks: {len(parent_texts)}")

        # Chia child chunks từ mỗi parent
        child_splitter = RecursiveCharacterTextSplitter(
            chunk_size=child_size,
            chunk_overlap=child_overlap,
            separators=["\n\n", "\n", ".", " "],
        )

        child_chunks: List[Document] = []
        for parent_id, parent_text in enumerate(parent_texts):
            child_texts = child_splitter.split_text(parent_text)

            for child_idx, child_text in enumerate(child_texts):
                child_chunks.append(Document(
                    page_content=child_text.strip(),
                    metadata={
                        "source":         str(file_path),
                        "file_type":      Path(file_path).suffix.lower(),
                        "chunk_index":    len(child_chunks),
                        "parent_id":      parent_id,
                        "parent_content": parent_text.strip(),
                        "child_index":    child_idx,
                        "char_count":     len(child_text),
                        "word_count":     len(child_text.split()),
                    },
                ))

        print(f"  Child chunks:  {len(child_chunks)}")
        print(f"  Avg children per parent: {len(child_chunks)/len(parent_texts):.1f}")
        self._print_stats(child_chunks)
        return child_chunks

    # ── Post-processing ──────────────────────────────────────

    def _post_process(self, chunks: List[Document], source_path: str) -> List[Document]:
        result: List[Document] = []

        for semantic_idx, chunk in enumerate(chunks):
            text = chunk.page_content.strip()

            if len(text) < settings.chunk_min_chars:
                continue

            sub_texts = (
                self._split_by_sentence_boundary(text)
                if len(text) > settings.chunk_max_chars
                else [text]
            )

            for sub_idx, sub_text in enumerate(sub_texts):
                if result and settings.chunk_sentence_overlap > 0:
                    tail = self._last_n_sentences(
                        result[-1].page_content,
                        settings.chunk_sentence_overlap,
                    )
                    if tail:
                        sub_text = tail + " " + sub_text

                result.append(Document(
                    page_content=sub_text.strip(),
                    metadata={
                        "source":         str(source_path),
                        "file_type":      Path(source_path).suffix.lower(),
                        "chunk_index":    len(result),
                        "semantic_group": semantic_idx,
                        "sub_chunk":      sub_idx,
                        "char_count":     len(sub_text),
                        "word_count":     len(sub_text.split()),
                    },
                ))

        return result

    def _split_by_sentence_boundary(self, text: str) -> List[str]:
        sentences = re.split(r"(?<=[.!?])\s+", text)
        sub_chunks: List[str] = []
        current = ""

        for sent in sentences:
            if len(current) + len(sent) + 1 <= settings.chunk_max_chars:
                current = (current + " " + sent).strip()
            else:
                if current:
                    sub_chunks.append(current)
                current = sent

        if current:
            sub_chunks.append(current)

        return sub_chunks or [text]

    @staticmethod
    def _last_n_sentences(text: str, n: int) -> str:
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        return " ".join(sentences[-n:]) if sentences else ""

    @staticmethod
    def _print_stats(chunks: List[Document]) -> None:
        if not chunks:
            return
        sizes = [c.metadata["char_count"] for c in chunks]
        print(
            f"  Stats chars - "
            f"min: {min(sizes)} | "
            f"max: {max(sizes)} | "
            f"avg: {int(np.mean(sizes))} | "
            f"median: {int(np.median(sizes))}"
        )