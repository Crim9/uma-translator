from unittest.mock import MagicMock, patch
import pytest
from core.cache import TranslationCache
from core.translator import Translator

@pytest.fixture
def cache(tmp_path):
    c = TranslationCache(str(tmp_path / "t.db")); yield c; c.close()

@pytest.fixture
def t(cache):
    with patch("deepl.Translator"):
        tr = Translator("key:fx", 500000, cache)
        m = MagicMock()
        m.translate_text.return_value = MagicMock(text="안녕하세요")
        m.get_usage.return_value = MagicMock(character=MagicMock(count=100))
        tr._client = m
        return tr

def test_api(t):
    r = t.translate("おはよう"); assert not r.cached and r.char_count > 0

def test_cache_hit(t, cache):
    cache.set("テスト", "테스트")
    r = t.translate("テスト"); assert r.cached and r.char_count == 0

def test_empty(t):
    assert t.translate("").translated == ""
