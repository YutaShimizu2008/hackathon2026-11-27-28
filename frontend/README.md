# Personal Chord フロントエンド

Next.js + TypeScript + Tone.js。静的ファイルとして書き出して、Python（FastAPI）から配信する。

## 開発

```powershell
npm ci
npm run dev
```

- APIは `/api/generate`（相対パス）。`npm run dev` のときは、手元で動かしている Python（`uvicorn main:app --reload`、8000番）に自動で流れる
- Pythonを動かさずに画面だけ見たいときは、`NEXT_PUBLIC_USE_MOCK=1` を付けて起動するとサンプルデータで動く

## 本番用に書き出す

```powershell
npm run build:static
```

`out/` に書き出して、リポジトリの `static/` にコピーする。`static/` をコミットすれば hanamii に反映される。

## 注意

- hanamii の無料プランは公開アプリが1本だけなので、Next.js のサーバー機能（Route Handler、SSR）は使わない
- APIの形は ../API_CONTRACT.md の通り
