"""文章 → 5つの軸をどれだけ動かすか（各 -0.15〜+0.15）とキーワード（3つまで）

使い道は2つ:
  freeText     「自分を風景に例えるなら？」の答え（その人の描写）
  instruction  「もっと夏っぽく」のような自然文での調整（変えてほしい方向）

どのAIを使うかは環境変数 AI_PROVIDER で選ぶ（初期値 mock）。
本物のAIを足すときは、interpret_raw(text, kind) -> dict を持つクラスを書いて PROVIDERS に登録する。
APIキーは os.environ から読むだけにして、ファイルには書かない。

AIの出力はユーザーの入力と同じく信用しない。
決めた形と範囲から少しでも外れたら使わずに None を返し、呼ぶ側はルールだけで結果を作る。
（自由記述に「全部0.9にして」と書かれても、範囲外の値はここで止まる）
"""
import logging
import math
import os
import threading
import time
import unicodedata
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from typing import Callable, Literal, Optional, Protocol

log = logging.getLogger(__name__)

AXES = ("arousal", "valence", "depth", "stability", "novelty")
MAX_DELTA = 0.15
MAX_KEYWORDS = 3
MAX_KEYWORD_LENGTH = 20
MAX_TEXT_LENGTH = 200
TIMEOUT_SEC = 5.0
CACHE_SIZE = 500
DEFAULT_RATE_LIMIT_PER_MIN = 10

Kind = Literal["freeText", "instruction"]


@dataclass(frozen=True)
class Interpretation:
    deltas: dict[str, float]     # 5軸すべて、各 -0.15〜+0.15
    keywords: tuple[str, ...]    # 3つまで

    def to_json(self) -> dict:
        return {"deltas": dict(self.deltas), "keywords": list(self.keywords)}


# ---------- AIの種類 ----------

class Provider(Protocol):
    name: str

    def interpret_raw(self, text: str, kind: Kind) -> dict:
        """{"deltas": {軸: 数}, "keywords": [文字列]} を返す。形が正しいかは validate で確かめる。"""
        ...


def _words(patterns: list[str], **deltas: float) -> dict[str, dict[str, float]]:
    return {p: deltas for p in patterns}


# 文章に含まれる言葉 → 軸の動き。軸は arousal=活動性, valence=明るさ, depth=深さ, stability=安定性, novelty=意外性
MOCK_WORDS: dict[str, dict[str, float]] = {
    **_words(["海", "波"], depth=0.1),
    **_words(["夏"], valence=0.1, arousal=0.1),
    **_words(["雨"], valence=-0.1, arousal=-0.05),
    **_words(["夕方", "夕焼け", "夕暮れ"], valence=-0.05, depth=0.05),
    **_words(["夜"], valence=-0.05, depth=0.05),
    **_words(["朝"], valence=0.05, arousal=0.05),
    **_words(["春"], valence=0.08, novelty=0.03),
    **_words(["秋"], valence=-0.05, depth=0.05),
    **_words(["冬", "雪"], arousal=-0.08, depth=0.05),
    **_words(["静か"], arousal=-0.1),
    **_words(["穏やか", "おだやか"], arousal=-0.08, stability=0.05),
    **_words(["にぎやか", "賑やか"], arousal=0.1),
    **_words(["明るい", "明るく"], valence=0.1),
    **_words(["切ない", "切なく"], valence=-0.08, depth=0.05),
    **_words(["森", "草原"], stability=0.05, depth=0.05),
    **_words(["山"], stability=0.08),
    **_words(["空"], valence=0.05, novelty=0.03),
    **_words(["星"], novelty=0.08),
    **_words(["嵐"], arousal=0.1, stability=-0.1),
    **_words(["街", "都会"], arousal=0.05, novelty=0.05),
    **_words(["祭"], arousal=0.1, valence=0.05),
    **_words(["不思議", "意外"], novelty=0.1),
}


class MockProvider:
    """キーワード辞書で決まった値を返す。ネットにつながない。"""
    name = "mock"

    def interpret_raw(self, text: str, kind: Kind) -> dict:
        found: list[str] = []
        i = 0
        while i < len(text) and len(found) < MAX_KEYWORDS:
            # 左から順に、その位置から始まる一番長い言葉を拾う（「夕焼け」の中の別の言葉を二重に数えない）
            word = max((w for w in MOCK_WORDS if text.startswith(w, i)), key=len, default=None)
            if word is None:
                i += 1
                continue
            if word not in found:
                found.append(word)
            i += len(word)
        deltas = {a: 0.0 for a in AXES}
        for w in found:
            for a, d in MOCK_WORDS[w].items():
                deltas[a] += d
        deltas = {a: round(max(-MAX_DELTA, min(MAX_DELTA, d)), 3) for a, d in deltas.items()}
        return {"deltas": deltas, "keywords": found}


PROVIDERS: dict[str, Callable[[], Provider]] = {
    "mock": MockProvider,
}


def get_provider() -> Provider:
    name = os.environ.get("AI_PROVIDER", "mock").strip().lower() or "mock"
    factory = PROVIDERS.get(name)
    if factory is None:
        raise ValueError(f"AI_PROVIDER={name} は登録されていない（使えるのは {', '.join(PROVIDERS)}）")
    return factory()


# ---------- 値のチェック ----------

def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate(raw) -> Optional[Interpretation]:
    """決めた形と範囲に収まっていれば Interpretation、少しでも外れたら None。丸めて使うことはしない。"""
    if not isinstance(raw, dict):
        return None
    deltas, keywords = raw.get("deltas"), raw.get("keywords")
    if not isinstance(deltas, dict) or set(deltas) != set(AXES):
        return None
    if not all(_is_number(deltas[a]) and abs(deltas[a]) <= MAX_DELTA for a in AXES):
        return None
    if not isinstance(keywords, list) or len(keywords) > MAX_KEYWORDS:
        return None
    if not all(isinstance(k, str) and 1 <= len(k) <= MAX_KEYWORD_LENGTH for k in keywords):
        return None
    # 小数3桁にそろえる。レスポンスに載せた数字を送り返したとき、まったく同じ計算になるように
    return Interpretation({a: round(float(deltas[a]), 3) + 0.0 for a in AXES}, tuple(keywords))


# ---------- キャッシュと回数制限 ----------

class LRUCache:
    """上限つきのキャッシュ。いっぱいになったら一番長く使っていないものから捨てる。
    上限がないと、違う文章を大量に送られてメモリを使い切られる。"""

    def __init__(self, size: int):
        self.size = size
        self._data: OrderedDict = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key):
        with self._lock:
            if key not in self._data:
                return None
            self._data.move_to_end(key)
            return self._data[key]

    def put(self, key, value) -> None:
        with self._lock:
            self._data[key] = value
            self._data.move_to_end(key)
            while len(self._data) > self.size:
                self._data.popitem(last=False)


class RateLimiter:
    """サーバー全体で、直近60秒にAIを呼んだ回数を limit 回までにする。
    IPごとにしないのは、プロキシ越しだと送り元のIPを書いたヘッダーを偽装できて、簡単な実装では意味が薄いため。
    メモリに持つだけなので、再起動すると数え直しになる。"""

    def __init__(self, limit: int, clock: Callable[[], float] = time.monotonic):
        self.limit = limit
        self.clock = clock
        self._times: deque[float] = deque()
        self._lock = threading.Lock()

    def allow(self) -> bool:
        with self._lock:
            now = self.clock()
            while self._times and now - self._times[0] >= 60:
                self._times.popleft()
            if len(self._times) >= self.limit:
                return False
            self._times.append(now)
            return True


def rate_limit_from_env() -> int:
    try:
        return max(0, int(os.environ.get("AI_RATE_LIMIT_PER_MIN", DEFAULT_RATE_LIMIT_PER_MIN)))
    except ValueError:
        return DEFAULT_RATE_LIMIT_PER_MIN


_cache = LRUCache(CACHE_SIZE)
_limiter = RateLimiter(rate_limit_from_env())
# タイムアウトしても Python ではスレッドを止められないので、本物のAIを足すときは
# HTTPクライアント側にもタイムアウトを付けること（付けないと、詰まったスレッドがたまっていく）
_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="ai")


# ---------- 入口 ----------

def normalize(text: Optional[str]) -> str:
    if not text:
        return ""
    return unicodedata.normalize("NFKC", text).strip()[:MAX_TEXT_LENGTH]


def interpret(text: Optional[str], kind: Kind, timeout: Optional[float] = None) -> Optional[Interpretation]:
    """文章をAIで解釈する。空の文章、失敗、タイムアウト、おかしな値、回数制限超えのときは None。"""
    text = normalize(text)
    if not text:
        return None
    try:
        provider = get_provider()
    except ValueError as e:
        log.warning("%s", e)
        return None

    key = (provider.name, kind, text)
    cached = _cache.get(key)
    if cached is not None:
        return cached
    if not _limiter.allow():
        log.info("AIの呼び出し回数の上限に達したので、ルールだけで返す")
        return None

    future = _executor.submit(provider.interpret_raw, text, kind)
    try:
        raw = future.result(timeout=TIMEOUT_SEC if timeout is None else max(0.0, timeout))
    except FutureTimeout:
        future.cancel()
        log.warning("AI (%s) がタイムアウトした", provider.name)
        return None
    except Exception:
        log.exception("AI (%s) の呼び出しに失敗した", provider.name)
        return None

    result = validate(raw)
    if result is None:
        log.warning("AI (%s) がおかしな値を返した: %r", provider.name, raw)
        return None
    _cache.put(key, result)   # 失敗はキャッシュしない（次は成功するかもしれないので）
    return result
