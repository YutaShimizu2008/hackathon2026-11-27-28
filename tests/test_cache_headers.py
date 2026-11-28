"""HTMLは毎回サーバーに確認させる（更新がブラウザに確実に反映されるように）"""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_pages_are_not_cached():
    for path in ("/", "/dev"):
        r = client.get(path)
        assert r.status_code == 200 and "text/html" in r.headers["content-type"]
        assert r.headers.get("cache-control") == "no-cache", path


def test_api_is_left_alone():
    assert "cache-control" not in client.get("/api/health").headers
