import { AppHeader } from "./app-header";

export function LoadingScreen() { return <main className="app-screen"><AppHeader /><section className="shell loading" aria-live="polite"><div className="pulse" /><p className="eyebrow">COMPOSING</p><h1>あなたの響きを探しています</h1></section></main>; }
