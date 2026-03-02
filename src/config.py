from typing import List
from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):

    # ── Gemini keys ──────────────────────────────────────────
    google_api_key: str = Field(..., env="GOOGLE_API_KEY")
    google_api_key_1: str = Field(default="", env="GOOGLE_API_KEY_1")
    google_api_key_2: str = Field(default="", env="GOOGLE_API_KEY_2")
    google_api_key_3: str = Field(default="", env="GOOGLE_API_KEY_3")
    google_api_key_4: str = Field(default="", env="GOOGLE_API_KEY_4")
    google_api_key_5: str = Field(default="", env="GOOGLE_API_KEY_5")
    google_api_key_6: str = Field(default="", env="GOOGLE_API_KEY_6")
    google_api_key_7: str = Field(default="", env="GOOGLE_API_KEY_7")
    google_api_key_8: str = Field(default="", env="GOOGLE_API_KEY_8")

    @property
    def google_api_keys_extra(self) -> List[str]:
        """Trả về list các key phụ"""
        return [
            k for k in [
                self.google_api_key_1,
                self.google_api_key_2,
                self.google_api_key_3,
                self.google_api_key_4,
                self.google_api_key_5,
                self.google_api_key_6,
                self.google_api_key_7,
                self.google_api_key_8
            ] if k
        ]

    @property
    def all_google_api_keys(self) -> List[str]:
        """Tất cả keys:"""
        return [self.google_api_key] + self.google_api_keys_extra

    # ── Embedding ────────────────────────────────────────────
    embedding_model: str = "models/gemini-embedding-001"
    embedding_task_chunking: str = "RETRIEVAL_DOCUMENT"
    embedding_task_query: str = "RETRIEVAL_QUERY"
    embedding_dim: int = 3072    # gemini-embedding-001 output dimension

    # ── LLM ──────────────────────────────────────────────────
    llm_model: str = "gemini-2.5-flash"

    # ── Milvus ───────────────────────────────────────────────
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    collection_name: str = "corrective_rag"

    # ── Retrieval ────────────────────────────────────────────
    top_k: int = 3
    relevance_threshold: float = 0.65

    # ── Chunking ─────────────────────────────────────────────
    chunk_breakpoint_type: str = "percentile"
    chunk_breakpoint_amount: float = 85.0
    chunk_min_chars: int = 100
    chunk_max_chars: int = 2000
    chunk_sentence_overlap: int = 1

    # ── Firecrawl ────────────────────────────────────────────
    firecrawl_api_key: str = Field(default="", env="FIRECRAWL_API_KEY")
    max_web_results: int = 3

    # ── Opik ─────────────────────────────────────────────────
    opik_api_key: str = Field(default="", env="OPIK_API_KEY")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()