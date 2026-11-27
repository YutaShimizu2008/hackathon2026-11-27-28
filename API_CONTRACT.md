# Personal Chord API 仕様（フロント向け）

この形さえ守れば、Python側の中身が変わってもフロントは直さなくていい。
形を変えたくなったら、勝手に変えずにお互い相談する。

## 公開の形（hanamii）

hanamii の無料プランは公開アプリが1本だけなので、**画面とAPIを1つのアプリにまとめる**。
Python（FastAPI）が `/api/...` でAPIを返し、`static/` フォルダの中身を画面として配信する。

フロント側のルール:

- **静的ファイル（HTML / CSS / JS）として出力できる形で作る。** Next.js のサーバー機能（SSR、APIルートなど）は使わない
- 完成した画面は `static/` に入れる（Vite などを使うなら、ビルド結果の `dist/` の中身を入れる）。`index.html` が入口
- APIは **相対パス** `/api/generate` で呼ぶ。本番もローカルも同じURLで動く

## 呼び出し方

```
POST /api/generate
Content-Type: application/json
```

サーバーを起動すると http://127.0.0.1:8000/docs で実際に試せる。

## リクエスト

```json
{
  "answers": {
    "q1": 4, "q2": 5, "q3": 2, "q4": 2, "q5": 3,
    "q6": 4, "q7": 4, "q8": 3, "q9": 2, "q10": 5,
    "q11": 4, "q12": 3, "q13": 3, "q14": 3, "q15": 3
  },
  "freeText": "夕方の静かな海",
  "seed": null,
  "adjust": null
}
```

| 項目 | 型 | 必須 | 意味 |
| - | - | - | - |
| answers | 質問ID → 1〜5 | ○ | 1=全く当てはまらない、5=とても当てはまる |
| freeText | 文字列（200字まで） | | 「自分を風景に例えるなら？」の答え。空なら `null` |
| seed | 整数 | | `null` なら毎回新しい曲。結果の `seed` を送り返すと同じ曲が再現される |
| adjust | `"brighter"` / `"surprising"` / `"calmer"` | | 再生成ボタン用（もっと明るく／もっと意外に／もっと穏やかに） |

質問ID（15問 = 5特性 × 3問。質問文は調整するかもしれないが、IDと1〜5の形は変わらない）:

| ID | 質問文 | 測る特性 |
| - | - | - |
| q1 | 新しい考え方や未知の体験に惹かれる | 開放性 |
| q2 | 予想外の展開を面白いと感じる | 開放性 |
| q3 | アートや物語の世界にはあまり興味がない | 開放性（逆） |
| q4 | 大勢の人と過ごすとエネルギーが湧く | 外向性 |
| q5 | 初対面の人ともすぐに話せる | 外向性 |
| q6 | 休日は一人で静かに過ごしたい | 外向性（逆） |
| q7 | 予定や順序が整っていると安心する | 誠実性 |
| q8 | やると決めたことは最後までやり切る | 誠実性 |
| q9 | 部屋や持ち物が散らかりがちだ | 誠実性（逆） |
| q10 | 人の感情や空気の変化によく気づく | 協調性 |
| q11 | 困っている人がいると放っておけない | 協調性 |
| q12 | 人に合わせるより、自分のペースを優先する | 協調性（逆） |
| q13 | 嫌なことがあっても、すぐに気持ちを切り替えられる | 情緒安定性 |
| q14 | プレッシャーのかかる場面でも落ち着いていられる | 情緒安定性 |
| q15 | ささいなことで不安になりやすい | 情緒安定性（逆） |

- 「（逆）」は逆転項目。向きの計算はPython側でやるので、**フロントはどの質問もそのまま1〜5を送ればいい**
- 画面に出す順番は、同じ特性の質問が続かないように混ぜる（例: q1, q4, q7, q10, q13, q2, q5, q8, …）。続けて聞くと、前の答えに引っ張られやすい
- 「測る特性」の列や特性名は画面に出さない。特に情緒安定性は、要件書のとおり否定的に受け取られる名前を出さない
- 15問を2分以内に終えられるように、タップしたら自動で次の質問に進む作りにする

## レスポンス

全体の例は `sample_response.json` を見る。

| 項目 | 画面での使い方 |
| - | - |
| title | 結果カードの見出し（例: 静かな冒険家） |
| summary | 結果カードの説明文 |
| chords | コード名の配列。結果画面に表示 |
| notes | 鳴らす音（下の「鳴らし方」） |
| disclaimer | **結果画面に必ず表示する**（要件 FR-09） |
| seed | 「この曲を共有」や再現用。URLに入れておく |
| functionalHarmony | 「音楽理論を見る」の中だけで表示。T / Tp / S / Sp / D / Sm（Sm は同主短調から借りたS） |
| key, mode, tempo | 「音楽理論を見る」の中だけで表示 |
| explanation | 「音楽理論を見る」の中で、コードごとの生成理由として表示。`index` は chords の何番目か |
| personalityFeatures, musicFeatures | 0〜1の数値。レーダーチャートなどに使える（任意） |
| usedAI | 自由記述をAIで解釈できたら true。失敗してルールだけで作ったら false |

## 鳴らし方

`notes` の1要素が1つの和音。

- `time`: 曲の頭から何秒後に鳴らすか
- `duration`: 何秒鳴らすか
- `midi`: 同時に鳴らす音のMIDI番号（60 = 真ん中のド = C4）

Tone.js を使う場合の例:

```js
// ブラウザはユーザーのクリック前に音を出せないので、再生ボタンの中で呼ぶ
await Tone.start();
const now = Tone.now();
for (const n of res.notes) {
  const names = n.midi.map((m) => Tone.Frequency(m, "midi").toNote());
  piano.triggerAttackRelease(names, n.duration, now + n.time);
}
```

## 今はダミー

Python側の本物ができるまでは、何を送っても `sample_response.json` と同じ中身が返る（`seed` だけ変わる）。
APIを呼ぶ処理は1つの関数にまとめておく。

```js
async function generate(req) {
  const r = await fetch("/api/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!r.ok) throw new Error(`API error: ${r.status}`);
  return r.json();
}
```

Pythonを動かさずに画面だけ作りたいときは、`fetch("/sample_response.json")` に一時的に置き換えて、手元の sample_response.json を読めばいい。

開発中に別のポート（Vite の 5173 など）で画面を動かす場合は、URLを `http://127.0.0.1:8000/api/generate` にすれば呼べる（CORSは許可済み）。Vite ならプロキシ設定で `/api` を 8000番に流せば、コードは相対パスのままでいい。

## エラー

- `422`: リクエストの形が違う（回答が1〜5の範囲外、項目名のタイプミスなど）。`detail` にどこが悪いか書いてある
