"""Personal Chord API

hanamii の無料プランは公開アプリが1本だけなので、
API（/api/...）と画面（static/ の中身）をこの1つのアプリから配信する。
"""
from pathlib import Path
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from engine import build_response

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
DEV_PAGE = BASE_DIR / "dev" / "index.html"

app = FastAPI(title="Personal Chord API")

# 本番は画面とAPIが同じアプリなのでCORSは要らない。
# 開発中にフロントを別のポート（例: localhost:5173）で動かすとき用。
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
    seed: Optional[int] = Field(default=None, ge=0, le=2**31 - 1)  # 同じseedなら同じ曲
    adjust: Optional[Literal["brighter", "surprising", "calmer"]] = None


api = APIRouter(prefix="/api")


@api.get("/health")
def health():
    return {"status": "ok"}


@api.post("/generate")
def generate(req: GenerateRequest):
    return build_response(req.answers, req.freeText, req.seed, req.adjust)


app.include_router(api)


# 動作確認ページ（static/ を差し替えても残るように別フォルダに置いている）
@app.get("/dev", include_in_schema=False)
def dev_page():
    return FileResponse(DEV_PAGE)


# 画面の配信。必ずAPIのルートより後に置く。
# 先に "/" をmountすると、/api/... へのリクエストまで静的ファイル扱いされて404になる。
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
