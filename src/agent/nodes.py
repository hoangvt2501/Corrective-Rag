from __future__ import annotations

from typing import Dict, Any
from ..config import settings
from ..retrieval.milvus_client import MilvusClient
from ..retrieval.retriever import Retriever
from ..aggregation.aggregator import merge_context
from ..generation.prompt_builder import build_prompt
from ..generation.generator import Generator

def retrieve_node(state: Dict[str, Any]) -> Dict[str, Any]:
    question = state["question"]

    milvus = MilvusClient(
        host=settings.milvus_host,
        port=settings.milvus_port,
        collection=settings.milvus_collection,
        dim=768,
    )
    retriever = Retriever(milvus)
    hits = retriever.retrieve(question, top_k=8)
    state["hits"] = hits
    return state

def generate_node(state: Dict[str, Any]) -> Dict[str, Any]:
    question = state["question"]
    hits = state.get("hits", [])
    context = merge_context(hits)
    prompt = build_prompt(question, context)
    gen = Generator(api_key=settings.openai_api_key)
    answer = gen.generate(prompt)
    state["answer"] = answer
    return state
