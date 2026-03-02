from __future__ import annotations

import json
from typing import TypedDict, List, Dict, Optional

from src.config import settings
from src.utils.key_manager import KeyManager
from src.utils.llm_client import call_llm
from langgraph.graph import StateGraph, END
from src.retrieval.retriever import Retriever
from src.evaluation.relevance_checker import RelevanceChecker
from src.tools.firecrawl_tool import FirecrawlTool
from src.aggregation.aggregator import ContextAggregator
from src.generation.generator import Generator


# ── State ────────────────────────────────────────────────────

class RAGState(TypedDict):
    query:               str
    route:               str        # "rag" | "web" | "direct"
    retrieved_contexts:  List[Dict]
    relevant_contexts:   List[Dict]
    irrelevant_contexts: List[Dict]
    web_contexts:        List[Dict]
    aggregated_context:  Optional[Dict]
    final_response:      Optional[str]
    needs_web_search:    bool
    no_document:         bool


# ── Router prompt ─────────────────────────────────────────────

ROUTER_PROMPT = """Phân loại câu hỏi sau vào 1 trong 3 luồng:

"rag"    - Câu hỏi liên quan đến tài liệu nội bộ đã upload, thông tin cụ thể về công ty/sản phẩm/dự án
"web"    - Câu hỏi cần thông tin thời gian thực: thời tiết, tin tức mới nhất, giá cổ phiếu, sự kiện hiện tại
"direct" - Câu hỏi thông thường: chào hỏi, kiến thức phổ thông, toán, lập trình, giải thích khái niệm

Câu hỏi: "{query}"

Trả lời CHỈ bằng JSON, KHÔNG giải thích, KHÔNG markdown:
{{"route": "rag" | "web" | "direct", "reason": "lý do ngắn gọn"}}"""


# ── Node functions ────────────────────────────────────────────

def router_node(state: RAGState, key_manager: KeyManager) -> dict:
    """Node 0: Phân loại câu hỏi → route đến luồng phù hợp."""
    prompt = ROUTER_PROMPT.format(query=state["query"])
    try:
        raw    = call_llm(prompt, key_manager, temperature=0, max_output_tokens=100)
        raw    = raw.strip()
        if raw.startswith("thought"):
            raw = raw[raw.find("{"):]
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.lower().startswith("json"):
                raw = raw[4:]
        start  = raw.find("{")
        end    = raw.rfind("}") + 1
        result = json.loads(raw[start:end])
        route  = result.get("route", "rag")
        reason = result.get("reason", "")
        print(f"  [Router] → {route.upper()} | {reason}")
        return {"route": route}
    except Exception as e:
        print(f"  [Router] Lỗi ({str(e)[:40]}) — fallback về RAG")
        return {"route": "rag"}


def retrieve_node(state: RAGState, retriever: Retriever) -> dict:
    """Node 1: Retrieve top-K chunks từ Milvus."""
    if retriever.milvus.count() == 0:
        print("  [!] Không có tài liệu nội bộ — chuyển sang web search")
        return {
            "retrieved_contexts": [],
            "needs_web_search":   True,
            "no_document":        True,
        }
    contexts = retriever.retrieve(state["query"])
    return {
        "retrieved_contexts": contexts,
        "no_document":        False,
    }


def relevance_check_node(state: RAGState, checker: RelevanceChecker) -> dict:
    """Node 2: LLM-as-Judge phân loại relevant / irrelevant."""
    relevant, irrelevant = checker.evaluate(
        state["query"],
        state["retrieved_contexts"],
    )
    needs_web = len(irrelevant) > 0 and len(relevant) < 2
    return {
        "relevant_contexts":   relevant,
        "irrelevant_contexts": irrelevant,
        "needs_web_search":    needs_web,
    }


def web_search_node(state: RAGState, firecrawl: FirecrawlTool) -> dict:
    """Node 3: Web search."""
    web_contexts = firecrawl.search(state["query"])
    return {"web_contexts": web_contexts}


def aggregate_node(state: RAGState, aggregator: ContextAggregator) -> dict:
    """Node 4: Merge relevant + web contexts."""
    aggregated = aggregator.merge(
        state.get("relevant_contexts", []),
        state.get("web_contexts", []),
    )
    return {"aggregated_context": aggregated}


def direct_node(state: RAGState, key_manager: KeyManager, format_history_fn) -> dict:
    """Node 5: Trả lời thẳng bằng LLM — không cần RAG hay web search."""
    history = format_history_fn()
    prompt  = f"""Bạn là trợ lý AI hữu ích. Trả lời ngắn gọn, tự nhiên.

{history}Người dùng: {state["query"]}
Trợ lý:"""
    try:
        response = call_llm(prompt, key_manager, temperature=0.7, max_output_tokens=1024)
        return {
            "final_response":     response,
            "aggregated_context": {"sources": [], "has_web_context": False},
        }
    except Exception as e:
        return {
            "final_response":     f"Lỗi: {str(e)}",
            "aggregated_context": {"sources": [], "has_web_context": False},
        }


def generate_node(state: RAGState, generator: Generator) -> dict:
    """Node 6: Sinh câu trả lời từ query + context + lịch sử hội thoại."""
    try:
        response = generator.generate(
            state["query"],
            state["aggregated_context"],
            no_document=state.get("no_document", False),
        )
        return {"final_response": response}
    except Exception as e:
        import traceback
        print(f"[ERROR generate_node] {traceback.format_exc()}")
        raise


# ── Conditional edges ─────────────────────────────────────────

def route_query(state: RAGState) -> str:
    route = state.get("route", "rag")
    if route == "direct":
        return "direct"
    if route == "web":
        return "web_search"
    return "retrieve"


def should_web_search(state: RAGState) -> str:
    if state.get("needs_web_search") or state.get("no_document"):
        print("  → Web search triggered")
        return "web_search"
    print("  → Skip web search")
    return "aggregate"


# ── Graph ─────────────────────────────────────────────────────

class CorrectiveRAGGraph:
    """
    3 luồng:
    direct → LLM trực tiếp  (chào hỏi, kiến thức phổ thông, toán, lập trình)
    web    → Web search      (thời tiết, tin tức mới)
    rag    → Corrective RAG  (câu hỏi liên quan tài liệu nội bộ)
    """

    def __init__(self, collection_name: str = None):
        print("[*] Khởi tạo CorrectiveRAGGraph...")
        self._retriever   = Retriever(collection_name=collection_name)
        self._checker     = RelevanceChecker()
        self._firecrawl   = FirecrawlTool()
        self._aggregator  = ContextAggregator()
        self._generator   = Generator()
        self._key_manager = KeyManager.for_llm()
        self._graph       = self._build()
        print("[OK] Graph sẵn sàng\n")

    def run(self, query: str) -> Dict:
        print(f"\n{'='*55}")
        print(f"[QUERY] {query}")
        print(f"{'='*55}")

        initial_state: RAGState = {
            "query":               query,
            "route":               "rag",
            "retrieved_contexts":  [],
            "relevant_contexts":   [],
            "irrelevant_contexts": [],
            "web_contexts":        [],
            "aggregated_context":  None,
            "final_response":      None,
            "needs_web_search":    False,
            "no_document":         False,
        }

        result = self._graph.invoke(initial_state)

        # Lưu history cho direct flow (RAG flow tự lưu trong generator)
        if result.get("route") == "direct":
            self._generator._history.append({
                "query":    query,
                "response": result["final_response"],
            })

        return {
            "query":           query,
            "final_response":  result["final_response"],
            "sources":         result["aggregated_context"].get("sources", []),
            "used_web_search": result["aggregated_context"].get("has_web_context", False),
            "route":           result.get("route", "rag"),
        }

    def clear_history(self):
        self._generator.clear_history()

    def _build(self):
        workflow = StateGraph(RAGState)

        workflow.add_node("router",
            lambda s: router_node(s, self._key_manager))
        workflow.add_node("retrieve",
            lambda s: retrieve_node(s, self._retriever))
        workflow.add_node("relevance_check",
            lambda s: relevance_check_node(s, self._checker))
        workflow.add_node("web_search",
            lambda s: web_search_node(s, self._firecrawl))
        workflow.add_node("aggregate",
            lambda s: aggregate_node(s, self._aggregator))
        workflow.add_node("direct",
            lambda s: direct_node(s, self._key_manager, self._generator._format_history))
        workflow.add_node("generate",
            lambda s: generate_node(s, self._generator))

        workflow.set_entry_point("router")

        # Router → 3 luồng
        workflow.add_conditional_edges(
            "router", route_query,
            {"direct": "direct", "web_search": "web_search", "retrieve": "retrieve"},
        )

        # RAG flow
        workflow.add_edge("retrieve", "relevance_check")
        workflow.add_conditional_edges(
            "relevance_check", should_web_search,
            {"web_search": "web_search", "aggregate": "aggregate"},
        )
        workflow.add_edge("web_search", "aggregate")
        workflow.add_edge("aggregate",  "generate")
        workflow.add_edge("generate",   END)
        workflow.add_edge("direct",     END)

        return workflow.compile()