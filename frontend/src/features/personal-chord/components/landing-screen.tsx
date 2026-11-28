import Image from "next/image";
import { AppHeader } from "./app-header";

export function LandingScreen({ onStart }: { onStart: () => void }) {
  return <main className="app-screen landing-screen"><AppHeader /><section className="landing-content"><Image className="hero-logo" src="/images/logo-groove-serifless-v2.png" alt="PERSONAL CHORD" width={2172} height={724} priority /><h1>15の質問から、<br />コード進行を作ります。</h1><p className="lead">回答の傾向を5つの音楽的な特徴に変換し、あなた向けのコード進行を生成します。</p><button className="primary-button" onClick={onStart}>はじめる <span aria-hidden="true">→</span></button><p className="microcopy">約2分・登録不要</p><div className="record-artwork" aria-hidden="true"><div className="vinyl"><i><span>PERSONAL<br />CHORD</span></i></div><div className="record-cover"><span className="jacket-title"><small>PERSONAL</small><strong>CHORD</strong></span><small>YOUR SOUND · 2026</small></div></div></section></main>;
}
