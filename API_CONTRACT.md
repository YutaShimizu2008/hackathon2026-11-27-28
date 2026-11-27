# Personal Chord API 仕様（フロント向け）

この形さえ守れば、Python側の中身が変わってもフロントは直さなくていい。
形を変えたくなったら、勝手に変えずにお互い相談する。

## 公開の形（hanamii）

hanamii の無料プランは公開アプリが1本だけなので、**画面とAPIを1つのアプリにまとめる**。
Python（FastAPI）が `/api/...` でAPIを返し、`static/` フォルダの中身を画面として配信する。

フロント側のルール:

- **静的ファイル（HTML / CSS / JS）として出力できる形で作る。** Next.js のサーバー機能（SSR、APIルートなど）は使わない
- 完成した画面は `static/` に入れる（Vite などを使うなら、ビルド結果の `dist/` の中身を入れる）。`index.html` が入口
- フロントのソースを置くなら `frontend/` に。**リポジトリの一番上に `package.json` を置かない**（hanamii がNode.jsのアプリと判断するかもしれないため）
- APIは **相対パス** `/api/generate` で呼ぶ。本番もローカルも同じURLで動く

動作確認用のページが `/dev` にある（`static/` を差し替えても消えない）。APIの返り値と音を確かめたいときに使う。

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
| answers | 質問ID → 1〜5 | ○ | 1=全く当てはまらない、5=とても当てはまる。足りない質問があっても動く |
| freeText | 文字列（200字まで） | | 「自分を風景に例えるなら？」の答え。空なら `null`（今はまだ生成に使っていない） |
| seed | 0〜2147483647 の整数 | | `null` なら毎回新しい曲。結果の `seed` を送り返すと同じ曲が再現される |
| adjust | `"brighter"` / `"surprising"` / `"calmer"` | | 再生成ボタン用（もっと明るく／もっと意外に／もっと穏やかに） |

### ボタンの使い方

- **別パターン**: 同じ `answers` で `seed: null` を送る
- **もっと明るく / 意外に / 穏やかに**: 同じ `answers` と、**今表示している結果の `seed`** を送り、`adjust` を付ける。押す前と必ず違う音になる
- **共有・再現**: `answers` と `seed`（と `adjust`）があれば同じ結果になる。URLに入れておけばいい

### 質問

15問 = 5特性 × 3問。質問文は調整するかもしれないが、IDと1〜5の形は変わらない。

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

全体の例は `sample_response.json`（本物のエンジンで作ったもの）を見る。

| 項目 | 画面での使い方 |
| - | - |
| title | 結果カードの見出し（例: 奥深い散歩人） |
| summary | 結果カードの説明文 |
| chords | コード名の配列（4〜8個）。結果画面に表示 |
| notes | 鳴らす音（下の「鳴らし方」） |
| disclaimer | **結果画面に必ず表示する**（要件 FR-09） |
| seed | 再現・共有・再生成ボタン用 |
| functionalHarmony | 「音楽理論を見る」の中だけで表示。chords と同じ長さ |
| degrees | 度数（I、VIm、♭VI など）。「音楽理論を見る」用。chords と同じ長さ |
| key, mode, tempo | 「音楽理論を見る」用。mode は `"major"`（長調）か `"minor"`（短調） |
| explanation | コードごとの生成理由（目立つコードだけ）。`index` は chords の何番目か |
| musicReasons | **どの性格がどの響きに反映されたか**（下で説明） |
| personalityFeatures, musicFeatures | 0〜1の数値。レーダーチャートなどに使える（任意） |
| usedAI | 自由記述をAIで解釈できたら true。今はまだ使っていないので常に false |
| adjust | 送った adjust がそのまま返る |

### functionalHarmony の記号

| 記号 | 意味 |
| - | - |
| T | トニック（帰る場所） |
| Tp | トニックの代理（長調はVIm、短調は♭III） |
| Dp | 寄り道の和音（長調はIIIm、短調は♭VII） |
| S | サブドミナント（広がり） |
| Sp | サブドミナントの代理（長調はIIm、短調は♭VI） |
| D | ドミナント（緊張、帰りたくなる） |
| Sm | 長調で、同主短調から借りたIVm |
| bVI | 長調で、同主短調から借りた♭VI |
| S+ | 短調で、同主長調から借りたIV |
| bII | 短調で使うナポリの和音（♭II） |

### musicReasons

5つの音の特徴ごとに1つずつ、この順で並ぶ: 活動性、明るさ、深さ、安定性、意外性。

```json
{
  "axis": "arousal",
  "label": "活動性",
  "value": 0.05,
  "effect": "テンポ64BPM、コードは4拍ごとに切り替え",
  "contributions": [
    { "trait": "extraversion", "label": "外向性", "delta": -0.3 },
    { "trait": "agreeableness", "label": "協調性", "delta": -0.15 }
  ],
  "adjust": 0.0
}
```

- `value` = 0.5 + contributions の delta の合計 + adjust（0〜1に収める）
- 表示例: 「活動性 0.05 ← 外向性 −0.30、協調性 −0.15 → テンポ64BPM、コードは4拍ごとに切り替え」
- `adjust` は再生成ボタンで動いた分

## 鳴らし方

`notes` の1要素が1つの和音（chords と同じ順番・同じ数）。

- `time`: 曲の頭から何秒後に鳴らすか
- `duration`: 何秒鳴らすか（最後の和音だけ2倍の長さ）
- `midi`: 同時に鳴らす音のMIDI番号（60 = 真ん中のド = C4）。先頭が低音（根音）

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

ライブラリなしで鳴らす例は `dev/index.html` の「簡易ピアノ（Web Audio）」の部分にある。

## APIを呼ぶ関数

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

Pythonを動かさずに画面だけ作りたいときは、`fetch("/sample_response.json")` に一時的に置き換えて手元のファイルを読めばいい。

開発中に別のポート（Vite の 5173 など）で画面を動かす場合は、URLを `http://127.0.0.1:8000/api/generate` にすれば呼べる（CORSは許可済み）。Vite ならプロキシ設定で `/api` を 8000番に流せば、コードは相対パスのままでいい。

## エラー

- `422`: リクエストの形が違う（回答が1〜5の範囲外、adjust の綴り違い、seed が範囲外など）。`detail` にどこが悪いか書いてある
