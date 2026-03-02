from __future__ import annotations

import time
import threading
from typing import List, Optional

from src.config import settings


class KeyManager:
    """
    Quản lý pool API keys thông minh:
    - Thử key hiện tại
    - Bị 429 → đánh dấu cooldown → sang key tiếp theo
    - Tất cả bị limit → chờ key nào hết cooldown sớm nhất
    - Thread-safe cho web server 
    """

    COOLDOWN_SECONDS = 61 

    def __init__(self, keys: List[str]):
        if not keys:
            raise ValueError("Cần ít nhất 1 API key")

        self._keys      = keys
        self._cooldowns = {k: 0.0 for k in keys}  # timestamp hết cooldown
        self._current   = 0   # index key đang dùng
        self._lock      = threading.Lock()

        print(f"  KeyManager: {len(keys)} key(s) sẵn sàng")

    # ── Public API ───────────────────────────────────────────

    def get_available_key(self) -> str:
        """
        Trả về key khả dụng ngay lập tức.
        Nếu tất cả đang cooldown → chờ key nào hết sớm nhất.
        """
        with self._lock:
            now = time.time()

            # Tìm key khả dụng bắt đầu từ key hiện tại
            for i in range(len(self._keys)):
                idx = (self._current + i) % len(self._keys)
                key = self._keys[idx]

                if self._cooldowns[key] <= now:
                    self._current = idx  # cập nhật vị trí hiện tại
                    return key

            # Tất cả đang cooldown → tìm key hết cooldown sớm nhất
            earliest_key  = min(self._cooldowns, key=self._cooldowns.get)
            wait_seconds  = self._cooldowns[earliest_key] - now
            print(f"\n  [!] Tất cả {len(self._keys)} keys đang cooldown "
                  f"— chờ {wait_seconds:.1f}s...")
            time.sleep(wait_seconds + 0.5)  # +0.5s buffer
            return earliest_key

    def mark_rate_limited(self, key: str):
        """Đánh dấu key bị 429 — cooldown 61s."""
        with self._lock:
            self._cooldowns[key] = time.time() + self.COOLDOWN_SECONDS
            available = sum(
                1 for k, t in self._cooldowns.items()
                if t <= time.time()
            )
            print(f"\n  [!] Key ...{key[-6:]} rate limited "
                  f"— cooldown 61s "
                  f"({available}/{len(self._keys)} keys còn khả dụng)")

    def available_count(self) -> int:
        """Số keys hiện đang khả dụng (không trong cooldown)."""
        now = time.time()
        return sum(1 for t in self._cooldowns.values() if t <= now)

    # ── Singleton factories ──────────────────────────────────

    @classmethod
    def for_embedding(cls) -> "KeyManager":
        return cls(settings.all_google_api_keys)

    @classmethod
    def for_llm(cls) -> "KeyManager":
        return cls(settings.all_google_api_keys)