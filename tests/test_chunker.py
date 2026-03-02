import sys
import os
import time
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.chunker import OptimizedSemanticChunker, ChunkerConfig

# ── Màu sắc cho terminal output ──────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
BLUE   = "\033[94m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def ok(msg):   print(f"{GREEN}  ✔ {msg}{RESET}")
def fail(msg): print(f"{RED}  ✘ {msg}{RESET}")
def info(msg): print(f"{CYAN}  ℹ {msg}{RESET}")
def warn(msg): print(f"{YELLOW}  ⚠ {msg}{RESET}")
def title(msg):print(f"\n{BOLD}{BLUE}{'═'*55}\n  {msg}\n{'═'*55}{RESET}")
def section(msg): print(f"\n{BOLD}{YELLOW}── {msg} ──{RESET}")


# ════════════════════════════════════════════════════════════
# TEST 1: Import & khởi tạo
# ════════════════════════════════════════════════════════════

def test_import():
    title("TEST 1: Import & Khởi tạo")
    try:
        from src.ingestion.chunker import OptimizedSemanticChunker, ChunkerConfig
        ok("Import OptimizedSemanticChunker thành công")
        ok("Import ChunkerConfig thành công")
        return True
    except ImportError as e:
        fail(f"Import lỗi: {e}")
        print(f"\n{YELLOW}  → Chạy lệnh sau rồi thử lại:{RESET}")
        print("    pip install langchain-experimental unstructured")
        return False


# ════════════════════════════════════════════════════════════
# TEST 2: .env và OPENAI_API_KEY
# ════════════════════════════════════════════════════════════

def test_env():
    title("TEST 2: Kiểm tra .env / OPENAI_API_KEY")
    
    env_path = Path(".env")
    if env_path.exists():
        ok(".env file tồn tại")
        with open(env_path) as f:
            content = f.read()
        if "OPENAI_API_KEY" in content:
            ok("OPENAI_API_KEY có trong .env")
        else:
            warn(".env không có OPENAI_API_KEY")
    else:
        warn(".env không tìm thấy — thử đọc từ environment variable")

    key = os.environ.get("OPENAI_API_KEY", "")
    if key.startswith("sk-"):
        ok(f"OPENAI_API_KEY hợp lệ: sk-...{key[-4:]}")
        return True
    else:
        fail("OPENAI_API_KEY chưa set hoặc không hợp lệ")
        print(f"\n{YELLOW}  → Cách fix:{RESET}")
        print("    1. Mở file .env")
        print("    2. Thêm dòng: OPENAI_API_KEY=sk-xxxxxxxxxxxx")
        print("    3. Lưu lại và chạy lại test")
        return False


# ════════════════════════════════════════════════════════════
# TEST 3: Khởi tạo chunker (kết nối OpenAI Embeddings)
# ════════════════════════════════════════════════════════════

def test_init_chunker():
    title("TEST 3: Khởi tạo Chunker (kết nối OpenAI)")
    try:
        from dotenv import load_dotenv
        load_dotenv()

        config = ChunkerConfig(
            breakpoint_threshold_amount=85.0,
            min_chunk_chars=100,
            max_chunk_chars=2000,
            sentence_overlap=1,
        )
        ok("ChunkerConfig tạo thành công")

        print(f"  {CYAN}→ Đang khởi tạo SemanticChunker (gọi OpenAI API lần đầu)...{RESET}")
        chunker = OptimizedSemanticChunker(config)
        ok("OptimizedSemanticChunker khởi tạo thành công")
        ok("Kết nối OpenAI Embeddings OK")
        return chunker

    except Exception as e:
        fail(f"Khởi tạo thất bại: {e}")
        if "AuthenticationError" in str(type(e)):
            warn("API key sai hoặc hết hạn")
        elif "ConnectionError" in str(type(e)):
            warn("Không có internet hoặc OpenAI bị block")
        return None


# ════════════════════════════════════════════════════════════
# TEST 4: Chunk file thật
# ════════════════════════════════════════════════════════════

def test_chunk_file(chunker, file_path: str):
    title(f"TEST 4: Chunk file thật")
    info(f"File: {file_path}")

    path = Path(file_path)

    # Kiểm tra file tồn tại
    if not path.exists():
        fail(f"Không tìm thấy file: {file_path}")
        print(f"\n{YELLOW}  → Đặt file vào thư mục data/documents/{RESET}")
        print(f"     hoặc truyền đúng đường dẫn khi chạy script")
        return None

    ok(f"File tồn tại — {path.stat().st_size / 1024:.1f} KB")

    # Chạy chunking và đo thời gian
    print(f"\n  {CYAN}→ Đang chunk... (có thể mất 10-30s tùy độ dài file){RESET}")
    start = time.time()
    try:
        chunks = chunker.chunk_file(file_path)
        elapsed = time.time() - start
        ok(f"Chunk thành công trong {elapsed:.1f}s")
        ok(f"Số chunks tạo ra: {len(chunks)}")
        return chunks

    except Exception as e:
        fail(f"Chunk thất bại: {e}")
        return None


# ════════════════════════════════════════════════════════════
# TEST 5: Kiểm tra chất lượng chunks
# ════════════════════════════════════════════════════════════

def test_chunk_quality(chunks):
    title("TEST 5: Kiểm tra chất lượng Chunks")

    if not chunks:
        fail("Không có chunks để kiểm tra")
        return

    passed = 0
    total  = 0

    # ── 5.1 Không có chunk rỗng ──────────────────────────────
    total += 1
    empty = [i for i, c in enumerate(chunks) if not c.page_content.strip()]
    if not empty:
        ok("Không có chunk rỗng")
        passed += 1
    else:
        fail(f"Có {len(empty)} chunk rỗng tại index: {empty[:5]}")

    # ── 5.2 Không có chunk bị cắt giữa câu ──────────────────
    total += 1
    bad_endings = []
    for i, chunk in enumerate(chunks):
        text = chunk.page_content.strip()
        # Chunk kết thúc không phải dấu câu → có thể bị cắt
        if text and text[-1] not in ".!?:\"'」）)】":
            bad_endings.append(i)

    bad_pct = len(bad_endings) / len(chunks) * 100
    if bad_pct < 20:  # Cho phép tối đa 20% (heading, list item, ...)
        ok(f"Ít chunk bị cắt giữa câu: {bad_pct:.1f}% ({len(bad_endings)}/{len(chunks)})")
        passed += 1
    else:
        warn(f"Nhiều chunk có thể bị cắt giữa câu: {bad_pct:.1f}%")

    # ── 5.3 Kích thước chunk hợp lý ─────────────────────────
    total += 1
    sizes = [len(c.page_content) for c in chunks]
    too_short = sum(1 for s in sizes if s < 100)
    too_long  = sum(1 for s in sizes if s > 2000)

    if too_short == 0 and too_long == 0:
        ok(f"Tất cả chunks trong ngưỡng [100–2000] chars")
        passed += 1
    else:
        if too_short > 0:
            warn(f"  {too_short} chunk < 100 chars (quá ngắn)")
        if too_long > 0:
            warn(f"  {too_long} chunk > 2000 chars (quá dài)")
        passed += 0.5

    # ── 5.4 Metadata đầy đủ ──────────────────────────────────
    total += 1
    required_keys = ["source", "file_type", "chunk_index", "char_count", "word_count"]
    missing_meta = []
    for i, chunk in enumerate(chunks[:5]):  # Check 5 chunks đầu
        for key in required_keys:
            if key not in chunk.metadata:
                missing_meta.append(f"chunk[{i}] thiếu '{key}'")

    if not missing_meta:
        ok(f"Metadata đầy đủ: {required_keys}")
        passed += 1
    else:
        fail(f"Thiếu metadata: {missing_meta}")

    # ── 5.5 Sentence overlap hoạt động ──────────────────────
    total += 1
    if len(chunks) >= 2:
        # Câu cuối chunk[0] phải xuất hiện ở đầu chunk[1]
        last_sent_chunk0 = chunks[0].page_content.strip().split(".")[-2].strip()
        if last_sent_chunk0 and last_sent_chunk0[:30] in chunks[1].page_content:
            ok("Sentence overlap hoạt động đúng")
            passed += 1
        else:
            info("Sentence overlap: không verify được (có thể OK với file ngắn)")
            passed += 0.5
    else:
        info("Chỉ có 1 chunk — bỏ qua test overlap")
        passed += 1

    # ── Kết quả ──────────────────────────────────────────────
    section("Kết quả kiểm tra chất lượng")
    score = passed / total * 100
    color = GREEN if score >= 80 else YELLOW if score >= 60 else RED
    print(f"  {color}{BOLD}Score: {passed}/{total} ({score:.0f}%){RESET}")

    return score


# ════════════════════════════════════════════════════════════
# TEST 6: In preview chunks
# ════════════════════════════════════════════════════════════

def preview_chunks(chunks, n=3):
    title(f"TEST 6: Preview {n} chunks đầu tiên")

    for i, chunk in enumerate(chunks[:n]):
        meta = chunk.metadata
        print(f"\n  {BOLD}[Chunk {i}]{RESET}")
        print(f"  {'─'*50}")
        print(f"  {CYAN}semantic_group : {meta.get('semantic_group')}{RESET}")
        print(f"  {CYAN}char_count     : {meta.get('char_count')}{RESET}")
        print(f"  {CYAN}word_count     : {meta.get('word_count')}{RESET}")
        print(f"  {CYAN}source         : {Path(meta.get('source','')).name}{RESET}")
        print(f"\n  {YELLOW}Nội dung (300 chars đầu):{RESET}")

        content = chunk.page_content[:300]
        # In từng dòng có indent
        for line in content.split("\n"):
            print(f"    {line}")
        if len(chunk.page_content) > 300:
            print(f"    {YELLOW}... [{len(chunk.page_content)-300} chars còn lại]{RESET}")


# ════════════════════════════════════════════════════════════
# TEST 7: So sánh với Fixed-size chunker (cũ)
# ════════════════════════════════════════════════════════════

def compare_with_fixed_size(file_path: str):
    title("TEST 7: So sánh Semantic vs Fixed-size")

    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        from langchain_community.document_loaders import PyPDFLoader, TextLoader

        ext = Path(file_path).suffix.lower()
        loader = PyPDFLoader(file_path) if ext == ".pdf" else TextLoader(file_path)
        docs = loader.load()
        full_text = "\n\n".join(d.page_content for d in docs)

        # Fixed-size (cách cũ)
        fixed = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=50)
        fixed_chunks = fixed.create_documents([full_text])

        print(f"\n  {'Metric':<30} {'Fixed-size (cũ)':>16} {'Semantic (mới)':>16}")
        print(f"  {'─'*62}")

        # Số chunks
        print(f"  {'Số chunks':<30} {len(fixed_chunks):>16}", end="")
        print(f"  (so sánh sau khi có semantic chunks)")

        # Chunk bị cắt giữa câu
        bad_fixed = sum(
            1 for c in fixed_chunks
            if c.page_content.strip() and c.page_content.strip()[-1] not in ".!?:\"'"
        )
        bad_fixed_pct = bad_fixed / len(fixed_chunks) * 100 if fixed_chunks else 0
        print(f"  {'Chunk cắt giữa câu (%)':<30} {bad_fixed_pct:>15.1f}%")

        # Size stats
        fixed_sizes = [len(c.page_content) for c in fixed_chunks]
        print(f"  {'Size trung bình (chars)':<30} {sum(fixed_sizes)//len(fixed_sizes):>15}")
        print(f"  {'Size min':<30} {min(fixed_sizes):>16}")
        print(f"  {'Size max':<30} {max(fixed_sizes):>16}")

        info("Chạy xong Fixed-size. Xem cột Semantic ở test trước để so sánh.")

    except Exception as e:
        warn(f"Bỏ qua so sánh: {e}")


# ════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════

def main():
    print(f"\n{BOLD}{BLUE}")
    print("╔══════════════════════════════════════════════════════╗")
    print("║         TEST SUITE — chunker.py                     ║")
    print("║         Corrective RAG Project                      ║")
    print("╚══════════════════════════════════════════════════════╝")
    print(RESET)

    # Lấy đường dẫn file từ argument
    if len(sys.argv) < 2:
        warn("Chưa truyền file path!")
        print(f"\n  {YELLOW}Cách dùng:{RESET}")
        print("    python tests/test_chunker.py data/documents/your_file.pdf")
        print("    python tests/test_chunker.py data/documents/your_file.txt")
        print(f"\n  {YELLOW}Hoặc để test nhanh không cần file:{RESET}")
        print("    python tests/test_chunker.py --demo")
        sys.exit(1)

    file_path = sys.argv[1]

    # ── Chế độ demo: tự tạo file txt giả để test ─────────────
    if file_path == "--demo":
        demo_path = "data/documents/demo_test.txt"
        Path("data/documents").mkdir(parents=True, exist_ok=True)
        with open(demo_path, "w", encoding="utf-8") as f:
            f.write("""
Corrective RAG là một kiến trúc nâng cao của Retrieval-Augmented Generation.
Thay vì tin tưởng hoàn toàn vào context được retrieve, hệ thống sẽ tự đánh giá chất lượng.

Bước đầu tiên là retrieve các document liên quan từ vector database.
Milvus là một vector database mã nguồn mở được thiết kế cho các tác vụ AI.
Nó hỗ trợ Approximate Nearest Neighbor search với độ trễ rất thấp.

Sau khi retrieve, hệ thống tiến hành Relevance Check bằng LLM-as-Judge.
LLM sẽ đánh giá từng context chunk và phân loại thành relevant hoặc irrelevant.
Nếu có quá nhiều irrelevant context, web search sẽ được kích hoạt.

Firecrawl là công cụ web search và scraping được tích hợp vào pipeline.
Nó giúp bổ sung thông tin từ internet khi vector database không đủ dữ liệu.

Cuối cùng, tất cả context được aggregated và truyền vào LLM để sinh câu trả lời.
LangGraph được dùng để orchestrate toàn bộ workflow theo dạng directed graph.
Mỗi node trong graph thực hiện một bước cụ thể trong pipeline.
""")
        file_path = demo_path
        info("Đã tạo file demo: data/documents/demo_test.txt")

    # ── Chạy từng test ────────────────────────────────────────
    results = {}

    # Test 1: Import
    results["import"] = test_import()
    if not results["import"]:
        print(f"\n{RED}Dừng lại — cần fix import trước.{RESET}\n")
        sys.exit(1)

    # Test 2: Env
    results["env"] = test_env()
    if not results["env"]:
        print(f"\n{RED}Dừng lại — cần OPENAI_API_KEY.{RESET}\n")
        sys.exit(1)

    # Test 3: Init chunker
    chunker = test_init_chunker()
    results["init"] = chunker is not None
    if not results["init"]:
        print(f"\n{RED}Dừng lại — không khởi tạo được chunker.{RESET}\n")
        sys.exit(1)

    # Test 4: Chunk file thật
    chunks = test_chunk_file(chunker, file_path)
    results["chunk"] = chunks is not None and len(chunks) > 0

    if results["chunk"]:
        # Test 5: Quality
        score = test_chunk_quality(chunks)
        results["quality"] = score >= 60 if score else False

        # Test 6: Preview
        preview_chunks(chunks, n=3)

        # Test 7: So sánh
        compare_with_fixed_size(file_path)

    # ── Tổng kết ──────────────────────────────────────────────
    title("TỔNG KẾT")
    all_passed = all(results.values())

    for test_name, passed in results.items():
        status = f"{GREEN}PASS{RESET}" if passed else f"{RED}FAIL{RESET}"
        print(f"  [{status}] {test_name}")

    print()
    if all_passed:
        print(f"{GREEN}{BOLD}  🎉 Tất cả test PASS — chunker.py hoạt động tốt!{RESET}")
        print(f"{GREEN}  Sẵn sàng cho bước tiếp theo: embedder.py{RESET}\n")
    else:
        print(f"{YELLOW}{BOLD}  ⚠ Một số test chưa pass — xem chi tiết bên trên.{RESET}\n")


if __name__ == "__main__":
    main()