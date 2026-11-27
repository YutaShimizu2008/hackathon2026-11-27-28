"""Personal Chord API（ダミー版）

今は sample_response.json をそのまま返すだけ。
フロントとつなぐ確認ができたら、中身を本物の生成ロジックに差し替える。

hanamii の無料プランは公開アプリが1本だけなので、
API（/api/...）と画面（static/ の中身）をこの1つのアプリから配信する。
"""
import json
import random
from pathlib import Path
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).parent
SAMPLE_PATH = BASE_DIR / "sample_response.json"
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Personal Chord API")

# 本番は画面とAPIが同じアプリなのでCORSは要らない。
# 開発中に友達が別のポート（例: localhost:5173）から呼ぶとき用に残しておく。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 5段階の回答: 1=全く当てはまらない 〜 5=とても当てはまる
Likert = Annotated[int, Field(ge=1, le=5)]


class GenerateRequest(BaseModel):
    answers: dict[str, Likert]  # {"q1": 4, "q2": 2, ...}
    freeText: Optional[str] = Field(default=None, max_length=200)
    seed: Optional[int] = None  # 同じseedなら同じ曲。Noneなら新しい曲
    adjust: Optional[Literal["brighter", "surprising", "calmer"]] = None


api = APIRouter(prefix="/api")


@api.get("/health")
def health():
    return {"status": "ok"}


@api.post("/generate")
def generate(req: GenerateRequest):
    # Windowsは何も指定しないとShift_JIS系で読もうとして日本語で落ちるので utf-8 を明示
    data = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    data["seed"] = req.seed if req.seed is not None else random.randint(0, 2**31 - 1)
    return data


app.include_router(api)

# 画面の配信。必ずAPIのルートより後に置く。
# 先に "/" をmountすると、/api/... へのリクエストまで静的ファイル扱いされて404になる。
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
