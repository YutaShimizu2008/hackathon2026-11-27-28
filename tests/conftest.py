import pytest

import ai


@pytest.fixture(autouse=True)
def fresh_ai(monkeypatch):
    """テストは必ず mock で動かす（手元で AI_PROVIDER を設定していてもネットにつながない）。
    キャッシュと回数制限はテストごとに空にする。"""
    monkeypatch.setenv("AI_PROVIDER", "mock")
    monkeypatch.setattr(ai, "_cache", ai.LRUCache(ai.CACHE_SIZE))
    monkeypatch.setattr(ai, "_limiter", ai.RateLimiter(ai.DEFAULT_RATE_LIMIT_PER_MIN))
