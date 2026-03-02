from __future__ import annotations

from src.config import settings
from src.agent.graph import CorrectiveRAGGraph
from src.ingestion.pipeline import IngestionPipeline


def ingest(file_path: str):
    """Ingest 1 file vào Milvus."""
    pipeline = IngestionPipeline()
    pipeline.ingest_file(file_path)


def ingest_dir(dir_path: str):
    """Ingest toàn bộ files trong thư mục."""
    pipeline = IngestionPipeline()
    pipeline.ingest_directory(dir_path)


def chat(graph: CorrectiveRAGGraph):
    """Interactive chat loop."""
    print("\n" + "="*55)
    print("  Corrective RAG — Chat")
    print("  Gõ 'exit' để thoát | 'clear' để xóa lịch sử")
    print("="*55)

    while True:
        try:
            query = input("\nBạn: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n[*] Thoát.")
            break

        if not query:
            continue

        if query.lower() == "exit":
            print("[*] Thoát.")
            break

        if query.lower() == "clear":
            graph.clear_history()
            continue

        result = graph.run(query)

        print(f"\nBot: {result['final_response']}")

        if result["sources"]:
            print(f"\nNguồn: {', '.join(result['sources'])}")

        if result["used_web_search"]:
            print("[Web search được sử dụng]")


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]

    # ── python main.py ingest <file> ──────────────────────────
    if args and args[0] == "ingest":
        if len(args) < 2:
            print("Usage: python main.py ingest <file_or_dir>")
            sys.exit(1)
        import os
        target = args[1]
        if os.path.isdir(target):
            ingest_dir(target)
        else:
            ingest(target)

    # ── python main.py chat ───────────────────────────────────
    elif not args or args[0] == "chat":
        graph = CorrectiveRAGGraph()
        chat(graph)

    else:
        print("Usage:")
        print("  python main.py                        # chat mode")
        print("  python main.py ingest <file.pdf>      # ingest 1 file")
        print("  python main.py ingest <folder/>       # ingest thư mục")