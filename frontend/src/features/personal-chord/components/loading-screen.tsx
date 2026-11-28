import { AppHeader } from "./app-header";

export function LoadingScreen() { return <main className="app-screen" aria-busy="true"><AppHeader /><section className="shell loading" aria-live="polite"><div className="pulse" /><p className="eyebrow">COMPOSING</p><h1>あなたの響きを探しています</h1><p className="supporting">言葉を読み解くときは、少し時間がかかることがあります。</p></section></main>; }
