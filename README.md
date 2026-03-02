# Corrective RAG

Hệ thống hỏi đáp tài liệu thông minh với khả năng tự đánh giá và bổ sung thông tin từ web khi cần.

---

## Yêu cầu hệ thống

- Python 3.10+
- Conda (khuyến nghị)
- Docker Desktop
- Git

---

## Cài đặt lần đầu

### 1. Clone project

```bash
git clone <repo-url>
cd corrective-rag
```

### 2. Tạo môi trường Conda

```bash
conda create -n corrective-rag python=3.10
conda activate corrective-rag
```

### 3. Cài dependencies

```bash
pip install -r requirements.txt
```

### 4. Cấu hình biến môi trường

Tạo file `.env` ở root project:

```env
# ── Gemini API Keys (xoay vòng tự động khi rate limit) ──────
GOOGLE_API_KEY=AIza-key1
GOOGLE_API_KEY_2=AIza-key2
GOOGLE_API_KEY_3=AIza-key3
GOOGLE_API_KEY_4=AIza-key4
GOOGLE_API_KEY_5=AIza-key5

# ── Firecrawl (web search fallback) ─────────────────────────
FIRECRAWL_API_KEY=fc-xxxxxxxxxxxx

# ── Milvus (để mặc định nếu chạy local Docker) ──────────────
MILVUS_HOST=localhost
MILVUS_PORT=19530

# ── Model ────────────────────────────────────────────────────
LLM_MODEL=gemini-2.0-flash
EMBEDDING_MODEL=models/gemini-embedding-001

# ── Retrieval ────────────────────────────────────────────────
TOP_K=5
RELEVANCE_THRESHOLD=0.3
```

> **Lấy Gemini API key miễn phí:** https://aistudio.google.com/apikey  
> **Lấy Firecrawl API key miễn phí:** https://firecrawl.dev (500 credits/tháng)

### 5. Khởi động Milvus (Docker)

```bash
# Không cần activate env — Docker chạy độc lập
docker compose up -d

# Kiểm tra trạng thái — chờ tất cả healthy
docker compose ps
```

Output mong đợi:

```
NAME                STATUS
milvus-etcd         running (healthy)
milvus-minio        running (healthy)
milvus-standalone   running (healthy)
```

---

## Chạy ứng dụng

### API Server

```bash
conda activate corrective-rag
uvicorn api:app --reload --port 8000
```

Mở Swagger UI: http://localhost:8000/docs

### Chat CLI (terminal)

```bash
conda activate corrective-rag
python main.py
```

### Ingest file tài liệu (CLI)

```bash
# Ingest 1 file
python main.py ingest "data/documents/tai-lieu.pdf"

# Ingest toàn bộ thư mục
python main.py ingest data/documents/
```

---

## Sử dụng API

### Upload file

```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@tai-lieu.pdf"
```

Response:

```json
{
  "session_id": "abc-123-def",
  "filename": "tai-lieu.pdf",
  "chunks": 48,
  "message": "Đã ingest thành công 48 chunks"
}
```

### Hỏi đáp

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -H "x-session-id: abc-123-def" \
  -d '{"query": "học phí là bao nhiêu?"}'
```

Response:

```json
{
  "query": "học phí là bao nhiêu?",
  "answer": "Học phí 12 tuần là NT$33,000...",
  "sources": ["tai-lieu.pdf"],
  "used_web_search": false,
  "route": "rag",
  "session_id": "abc-123-def"
}
```

### Xóa lịch sử hội thoại

```bash
curl -X POST http://localhost:8000/clear \
  -H "x-session-id: abc-123-def"
```

### Xóa toàn bộ session

```bash
curl -X DELETE http://localhost:8000/session \
  -H "x-session-id: abc-123-def"
```

---

## Cấu trúc project

```
corrective-rag/
├── main.py                  # Entry point CLI
├── api.py                   # FastAPI server
├── docker-compose.yml       # Milvus stack
├── requirements.txt
├── .env                     # API keys (không commit)
│
├── src/
│   ├── config.py            # Cấu hình tập trung
│   ├── utils/
│   │   ├── key_manager.py   # Xoay API key tự động
│   │   └── llm_client.py    # Gemini LLM wrapper
│   ├── ingestion/
│   │   ├── chunker.py       # Parent-Child chunking
│   │   ├── embedder.py      # Gemini embedding
│   │   └── pipeline.py      # Ingestion pipeline
│   ├── retrieval/
│   │   ├── milvus_client.py # Milvus CRUD
│   │   └── retriever.py     # Vector search
│   ├── evaluation/
│   │   └── relevance_checker.py  # LLM-as-Judge
│   ├── tools/
│   │   └── firecrawl_tool.py     # Web search
│   ├── aggregation/
│   │   └── aggregator.py    # Merge contexts
│   ├── generation/
│   │   └── generator.py     # LLM generation + history
│   └── agent/
│       └── graph.py         # LangGraph workflow
│
└── data/
    └── documents/           # Upload files vào đây
```

---

## Pipeline hoạt động như thế nào

```
User gửi câu hỏi
        ↓
   Router (LLM phân loại)
        ↓
┌───────┬────────┬─────────┐
│ direct│  rag   │   web   │
│       │        │         │
│  LLM  │Retrieve│  Web    │
│ trực  │→Check  │ Search  │
│ tiếp  │→Search?│         │
└───────┴────────┴─────────┘
        ↓
   LLM Generate
        ↓
   Trả lời user
```

| Route  | Khi nào dùng                                   | Số API calls |
| ------ | ---------------------------------------------- | ------------ |
| direct | Chào hỏi, toán, lập trình, kiến thức phổ thông | 2            |
| rag    | Câu hỏi về tài liệu đã upload                  | 7-8          |
| web    | Thời tiết, tin tức, thông tin thời gian thực   | 3            |

---

## Quản lý Docker hàng ngày

```bash
# Khởi động Milvus
docker compose up -d

# Tắt (giữ data)
docker compose stop

# Xem logs nếu lỗi
docker compose logs milvus

# Xóa toàn bộ data (reset)
docker compose down -v
```

---

## Lưu ý về Rate Limit

Free tier Gemini giới hạn **100 requests/phút/key**.

Giải pháp: thêm nhiều API key vào `.env` — hệ thống tự xoay vòng:

```
3 keys  → 300 req/phút  (~30 users đồng thời)
5 keys  → 500 req/phút  (~50 users đồng thời)
10 keys → 1000 req/phút (~100 users đồng thời)
```

Mỗi Gmail account = 1 API key miễn phí tại https://aistudio.google.com/apikey
