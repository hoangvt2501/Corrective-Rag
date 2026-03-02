# 🤖 Corrective RAG

> **Retrieval-Augmented Generation với cơ chế tự động sửa lỗi** — kết hợp Milvus vector search, Gemini LLM, và FireCrawl web search để trả lời chính xác ngay cả khi tài liệu nội bộ không đủ thông tin.

---

## Workflow Architecture

![Corrective RAG Workflow](./asset/workflow_aizen.gif)

### Các bước xử lý

```
User Query
    │
    ▼
┌─────────┐    ┌──────────┐    ┌──────────────┐    ┌───────────┐    ┌──────────┐
│  Router │───▶│ Retrieve │───▶│  Relevance   │───▶│ Aggregate │───▶│ Generate │──▶ Answer
│  (LLM)  │    │ (Milvus) │    │  Check       │    │           │    │ (Gemini) │
└────┬────┘    └──────────┘    └──────┬───────┘    └─────▲─────┘    └──────────┘
     │                                │ fallback          │
     │ direct                         ▼                   │
     │                         ┌──────────────┐           │
     │                         │  Web Search  │───────────┘
     │                         │ (FireCrawl)  │
     └────────────────────────▶└──────────────┘
          web
```

#### 1. **Router** — Phân loại câu hỏi

LLM phân tích câu hỏi và route vào 1 trong 3 luồng:

| Route    | Khi nào                      | Ví dụ                   |
| -------- | ---------------------------- | ----------------------- |
| `rag`    | Câu hỏi về tài liệu nội bộ   | "Học phí là bao nhiêu?" |
| `web`    | Cần thông tin thời gian thực | "Thời tiết hôm nay?"    |
| `direct` | Câu hỏi phổ thông / chào hỏi | "2 + 2 bằng mấy?"       |

#### 2. **Retrieve** — Vector Search

- Embed query bằng Google Embedding API
- Tìm top-K chunks gần nhất trong **Milvus** (COSINE similarity, HNSW index)
- Dùng **Parent-Child Chunking**: search trên child chunk nhỏ → trả về parent chunk đầy đủ ngữ cảnh

#### 3. **Relevance Check** — Đánh giá chất lượng

- So sánh COSINE score với ngưỡng (mặc định `0.75`)
- Chunk có score thấp → trigger Web Search fallback
- Chunk đủ tốt → đi thẳng vào Aggregate

#### 4. **Web Search** — FireCrawl fallback

- Được kích hoạt khi không có chunk nào đủ relevant
- Tìm kiếm web và crawl nội dung trang
- Kết quả được merge vào context

#### 5. **Aggregate** — Gộp context

- Dedup theo `parent_id` (tránh trùng lặp)
- Sort: vector DB trước, web sau
- Cắt theo `MAX_TOTAL_CHARS = 12,000`

#### 6. **Generate** — Sinh câu trả lời

- Build prompt với context + lịch sử hội thoại (sliding window 5 turns)
- Gọi **Gemini** để sinh câu trả lời
- Trả về kèm sources và route info

---

## Cài đặt

### Yêu cầu

- Python 3.10+
- Node.js 18+
- Docker (cho Milvus)

### 1. Clone & cài dependencies

```bash
git clone https://github.com/your-repo/corrective-rag
cd corrective-rag
pip install -r requirements.txt
```

### 2. Cấu hình `.env`

```env
# Google Gemini
GOOGLE_API_KEYS=key1,key2,key3   # nhiều key để tránh rate limit

# Milvus
MILVUS_HOST=localhost
MILVUS_PORT=19530

# FireCrawl
FIRECRAWL_API_KEY=your_key

# Model config
LLM_MODEL=gemini-1.5-flash
EMBEDDING_MODEL=models/embedding-001
EMBEDDING_DIM=768
TOP_K=5
RELEVANCE_THRESHOLD=0.75
```

### 3. Khởi động Milvus

```bash
docker run -d --name milvus \
  -p 19530:19530 -p 9091:9091 \
  milvusdb/milvus:latest standalone
```

### 4. Chạy Backend

```bash
# Windows PowerShell
$env:PYTHONPATH = "F:\path\to\corrective-rag"
python -m uvicorn src.api.main:app --reload

# Linux / macOS
PYTHONPATH=. uvicorn src.api.main:app --reload
```

### 5. Chạy Frontend

```bash
cd rag-frontend
npm install
npm run dev
```

Mở `http://localhost:3000`

---

## Cấu trúc thư mục

```
corrective-rag/
├── rag-frontend/              # React app (Vite)
│   └── src/App.jsx
│
├── src/
│   ├── api/main.py            # FastAPI server
│   ├── agent/graph.py         # LangGraph workflow
│   ├── ingestion/
│   │   ├── chunker.py         # Parent-Child SemanticChunker
│   │   ├── embedder.py        # Google Embedding
│   │   └── pipeline.py        # Ingestion orchestrator
│   ├── retrieval/
│   │   ├── retriever.py
│   │   └── milvus_client.py
│   ├── evaluation/
│   │   └── relevance_checker.py
│   ├── generation/
│   │   └── generator.py       # Gemini + sliding window history
│   ├── aggregation/
│   │   └── aggregator.py
│   ├── tools/
│   │   └── firecrawl_tool.py
│   ├── utils/
│   │   └── key_manager.py     # Multi-key rotation
│   └── config.py
│
├── data/documents/            # Upload PDF/TXT vào đây
├── .env
└── requirements.txt
```

---

## API Endpoints

| Method | Endpoint  | Mô tả                    |
| ------ | --------- | ------------------------ |
| `GET`  | `/health` | Kiểm tra server          |
| `POST` | `/upload` | Upload & ingest tài liệu |
| `POST` | `/query`  | Hỏi đáp                  |
| `POST` | `/clear`  | Xóa lịch sử hội thoại    |

### Ví dụ

```bash
# Upload tài liệu
curl -X POST http://localhost:8000/upload \
  -F "file=@document.pdf"

# Hỏi đáp
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Học phí là bao nhiêu?"}'
```

Response:

```json
{
  "query": "Học phí là bao nhiêu?",
  "answer": "Học phí 12 tuần: NT$33,000...",
  "sources": ["data/documents/thanh hoa.pdf"],
  "used_web_search": false,
  "route": "rag"
}
```

---

## Key Features

- **Parent-Child Chunking** — Search chính xác trên child chunk, trả về parent chunk đầy đủ ngữ cảnh
- **Multi-key Rotation** — Tự động xoay API key khi bị rate limit
- **3-route Router** — Phân loại câu hỏi thông minh trước khi xử lý
- **Sliding Window History** — Giữ 5 lượt hội thoại gần nhất cho context
- **COSINE + HNSW** — Vector search nhanh và chính xác

---

## Tech Stack

| Layer         | Technology                      |
| ------------- | ------------------------------- |
| LLM           | Google Gemini 1.5 Flash         |
| Embedding     | Google Embedding API (768 dims) |
| Vector DB     | Milvus (HNSW index)             |
| Orchestration | LangGraph                       |
| Web Search    | FireCrawl                       |
| Backend       | FastAPI + Python 3.10           |
| Frontend      | React + Vite                    |
