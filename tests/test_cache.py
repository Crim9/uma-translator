import pytest
from core.cache import TranslationCache

@pytest.fixture
def cache(tmp_path):
    c = TranslationCache(str(tmp_path / "test.db"))
    yield c
    c.close()

def test_miss(cache): assert cache.get("未登録") is None
def test_set_get(cache):
    cache.set("おはよう", "안녕하세요")
    assert cache.get("おはよう") == "안녕하세요"
def test_duplicate(cache):
    cache.set("A", "B"); cache.set("A", "C")
    assert cache.get("A") == "B"
def test_stats(cache):
    cache.set("X", "Y")
    s = cache.get_stats()
    assert s["total"] == 1 and s["size_bytes"] > 0
