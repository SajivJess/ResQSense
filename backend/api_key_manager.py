"""
API Key Manager for Gemini API.
Handles one or more API keys with automatic rotation and cooldown fallback on rate limits/failures.
"""

import os
import time
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()


class APIKeyManager:
    """Manages multiple Gemini API keys with automatic fallback."""

    def __init__(self, require_keys: bool = True):
        self.api_keys: List[str] = []
        self.current_index = 0
        self.failure_counts = {}
        self.last_failure_time = {}
        self.cooldown_period = 60  # seconds

        candidates: List[str] = []
        for env_name in ("GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2"):
            val = os.getenv(env_name, "").strip()
            if val:
                candidates.append(val)

        multi = os.getenv("GEMINI_API_KEYS", "")
        if multi:
            candidates.extend(k.strip() for k in multi.split(",") if k.strip())

        for key in candidates:
            if key not in self.api_keys:
                self.api_keys.append(key)
                self.failure_counts[key] = 0
                self.last_failure_time[key] = 0

        if not self.api_keys and require_keys:
            raise ValueError(
                "No Gemini API keys found. Set GEMINI_API_KEY (or GEMINI_API_KEY_1 / GEMINI_API_KEYS)."
            )

        if self.api_keys:
            print(f"[INFO] Loaded {len(self.api_keys)} Gemini API key(s)")
        else:
            print("[WARN] No Gemini API keys configured; running in deterministic rule-based mode.")

    def has_keys(self) -> bool:
        return bool(self.api_keys)

    def get_current_key(self) -> Optional[str]:
        """Get the current active API key, or None if unconfigured."""
        if not self.api_keys:
            return None

        for i in range(len(self.api_keys)):
            idx = (self.current_index + i) % len(self.api_keys)
            key = self.api_keys[idx]
            time_since_failure = time.time() - self.last_failure_time.get(key, 0)
            if time_since_failure > self.cooldown_period:
                self.current_index = idx
                return key

        return self.api_keys[self.current_index]

    def mark_failure(self, api_key: str, error_type: str = "unknown"):
        """Mark an API key as failed and rotate to the next (without logging secret material)."""
        if api_key in self.failure_counts:
            self.failure_counts[api_key] += 1
            self.last_failure_time[api_key] = time.time()
            key_num = self.api_keys.index(api_key) + 1
            print(
                f"[WARN] Gemini API key #{key_num} failed ({error_type}). "
                f"Failure count: {self.failure_counts[api_key]}"
            )
            self.rotate_key()

    def rotate_key(self):
        """Rotate to the next available API key."""
        if len(self.api_keys) > 1:
            self.current_index = (self.current_index + 1) % len(self.api_keys)
            print(f"[INFO] Rotated to Gemini API key #{self.current_index + 1}")

    def reset_failures(self, api_key: Optional[str] = None):
        """Reset failure count for a specific key or all keys."""
        if api_key:
            if api_key in self.failure_counts:
                self.failure_counts[api_key] = 0
                self.last_failure_time[api_key] = 0
        else:
            for key in self.api_keys:
                self.failure_counts[key] = 0
                self.last_failure_time[key] = 0

    def get_stats(self) -> dict:
        """Get statistics about API key usage."""
        return {
            "total_keys": len(self.api_keys),
            "current_key_index": self.current_index,
            "failure_counts": {
                f"key_{i + 1}": self.failure_counts.get(key, 0)
                for i, key in enumerate(self.api_keys)
            },
            "keys_in_cooldown": sum(
                1
                for key in self.api_keys
                if time.time() - self.last_failure_time.get(key, 0) < self.cooldown_period
            ),
        }


_api_key_manager: Optional[APIKeyManager] = None


def get_api_key_manager(require_keys: bool = False) -> APIKeyManager:
    """Get or create the global API key manager instance."""
    global _api_key_manager
    if _api_key_manager is None:
        _api_key_manager = APIKeyManager(require_keys=require_keys)
    return _api_key_manager


def get_gemini_api_key(required: bool = False) -> Optional[str]:
    """Get the current Gemini API key, or None when running without LLM credentials."""
    manager = get_api_key_manager(require_keys=required)
    key = manager.get_current_key()
    if required and not key:
        raise ValueError("No Gemini API key configured.")
    return key
