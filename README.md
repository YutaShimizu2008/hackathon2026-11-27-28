# Personal Chord

15問の性格質問から、その人をイメージしたコード進行を作って鳴らすWebアプリ。

## 動かし方

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

- 画面: http://127.0.0.1:8000（frontend/ を書き出したもの）
- 動作確認ページ: http://127.0.0.1:8000/dev
- API: http://127.0.0.1:8000/docs

テストは `pytest`。

## 構成

| ファイル | 役割 |
| - | - |
| personality.py | 回答 → 性格特性（5つ）→ 音楽の中間軸（活動性・明るさ・深さ・安定性・意外性） |
| harmony.py | 中間軸 → T・S・Dの骨格 → コード名と鳴らす音 |
| explain.py | タイトル、説明文、どの性格がどの響きに反映されたか |
| engine.py | 全体をつなぐ。seed による再現、再生成ボタン |
| main.py | API（/api/generate）と画面の配信 |
| frontend/ | フロントのソース（Next.js）。`npm run build:static` で static/ に書き出す |
| static/ | フロントの書き出し結果。Python がそのまま配信する |
| dev/ | 動作確認ページ |

APIの詳しい形は API_CONTRACT.md。

## 生成の考え方

性格とコード進行の対応に正解のデータはないので、学習ではなく、研究の傾向を参考にした対応表と音楽理論のルールで作っている。

1. 回答を性格特性にする（逆転項目あり）
2. 性格特性を重み付きで音楽の中間軸にする
3. 中間軸で遷移確率を変えたマルコフ連鎖で骨格の候補を40個作り、目標の「安定感」「意外さ」に一番近いものを選ぶ
4. 終止（全終止・変終止・偽終止）は安定性で決める
5. 前の和音から一番動きの少ない形を選んで鳴らす
