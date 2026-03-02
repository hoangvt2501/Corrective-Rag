# api.py
from __future__ import annotations

import os
import shutil
import uuid
from contextlib import asynccontextmanager
from typing import Dict, List, Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.config import settings
from src.retrieval.milvus_client import MilvusClient

UPLOAD_DIR = "data/documents"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ── Session cache ─────────────────────────────────────────────
# Lưu graph theo session_id để tránh khởi tạo lại mỗi request
graph_cache: Dict[str, object] = {}


def get_collection_name(session_id: str) -> str:
    """Tên collection Milvus theo session."""
    return f"rag_{session_id.replace('-', '_')}"


def get_or_create_graph(session_id: str):
    """Lấy graph từ cache hoặc tạo mới."""
    from src.agent.graph import CorrectiveRAGGraph
    if session_id not in graph_cache:
        collection_name = get_collection_name(session_id)
        graph_cache[session_id] = CorrectiveRAGGraph(collection_name=collection_name)
        print(f"  [*] Tạo graph mới cho session: {session_id[:8]}...")
    return graph_cache[session_id]


def invalidate_session(session_id: str):
    """Xóa graph cache khi upload file mới."""
    if session_id in graph_cache:
        del graph_cache[session_id]
        print(f"  [*] Invalidate cache session: {session_id[:8]}...")


# ── Lifespan ──────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[*] Server starting...")
    yield
    print("[*] Server shutting down...")
    graph_cache.clear()


app = FastAPI(
    title="Corrective RAG API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Schemas ──────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    query:           str
    answer:          str
    sources:         List[str]
    used_web_search: bool
    route:           str
    session_id:      str

class UploadResponse(BaseModel):
    session_id:  str
    filename:    str
    chunks:      int
    message:     str

class ClearResponse(BaseModel):
    message: str


# ── Endpoints ─────────────────────────────────────────────────

@app.get("/health")
def health():
    return {
        "status":        "ok",
        "model":         settings.llm_model,
        "active_sessions": len(graph_cache),
    }


@app.post("/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    x_session_id: Optional[str] = Header(default=None),
):
    """
    Upload và ingest file vào Milvus.
    - Nếu có x_session_id: dùng session đó (ghi đè data cũ)
    - Nếu không: tạo session_id mới tự động
    """
    allowed = {".pdf", ".txt", ".md", ".html", ".htm"}
    ext = os.path.splitext(file.filename)[1].lower()

    if ext not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Định dạng không hỗ trợ: {ext}. Allowed: {allowed}"
        )

    # Tạo hoặc dùng session_id
    session_id      = x_session_id or str(uuid.uuid4())
    collection_name = get_collection_name(session_id)

    # Xóa data cũ của session này
    from src.retrieval.milvus_client import MilvusClient
    MilvusClient(collection_name=collection_name).drop()

    # Invalidate graph cache cũ
    invalidate_session(session_id)

    # Lưu file
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Ingest vào collection của session
    try:
        from src.ingestion.pipeline import IngestionPipeline
        pipeline = IngestionPipeline(collection_name=collection_name)
        count    = pipeline.ingest_file(file_path)

        return UploadResponse(
            session_id = session_id,
            filename   = file.filename,
            chunks     = count,
            message    = f"Đã ingest thành công {count} chunks",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/query", response_model=QueryResponse)
def query(
    request: QueryRequest,
    x_session_id: Optional[str] = Header(default=None),
):
    """
    Hỏi đáp với Corrective RAG.
    x_session_id: session từ bước upload
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query không được rỗng")

    session_id = x_session_id or "default"

    try:
        graph  = get_or_create_graph(session_id)
        result = graph.run(request.query)

        return QueryResponse(
            query           = result["query"],
            answer          = result["final_response"],
            sources         = result["sources"],
            used_web_search = result["used_web_search"],
            route           = result.get("route", "rag"),
            session_id      = session_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clear", response_model=ClearResponse)
def clear_history(
    x_session_id: Optional[str] = Header(default=None),
):
    """Xóa lịch sử hội thoại của session."""
    session_id = x_session_id or "default"
    if session_id in graph_cache:
        graph_cache[session_id].clear_history()
    return ClearResponse(message=f"Đã xóa lịch sử session {session_id[:8]}...")


@app.delete("/session")
def delete_session(x_session_id: Optional[str] = Header(default=None)):
    session_id      = x_session_id or "default"
    collection_name = get_collection_name(session_id)

    MilvusClient(collection_name=collection_name).drop()
    invalidate_session(session_id)

    return {"message": f"Đã xóa session {session_id[:8]}..."}