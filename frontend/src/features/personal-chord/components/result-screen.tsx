import type { Adjustment, GenerateResponse } from "@/types/api";
import { useChordPlayer } from "../hooks/use-chord-player";
import { AppHeader } from "./app-header";
type Props = { result: GenerateResponse; onRestart: () => void; onAdjust: (adjustment: Adjustment) => void };
const personalityLabels: Record<string, string> = {
  openness: "好奇心",
  extraversion: "社交性",
  conscientiousness: "整然さ",
  agreeableness: "共感性",
  emotionalStability: "しなやかさ",
};
export function ResultScreen({ result, onRestart, onAdjust }: Props) {
  const { isPlaying, play, stop } = useChordPlayer();
  return <main className="app-screen"><AppHeader /><div className="shell result-shell">
    <header className="result-heading"><p className="eyebrow">YOUR PERSONAL CHORD</p><h1>{result.title}</h1><p>{result.summary}</p></header>
    <section className="result-card"><div className="chord-grid">{result.chords.map((chord, index) => <div className="chord" key={`${chord}-${index}`}><span>{String(index + 1).padStart(2, "0")}</span><strong>{chord}</strong><small>{index === result.chords.length - 1 ? "END" : "NEXT"}</small></div>)}</div><button className="primary-button play-button" onClick={() => isPlaying ? stop() : void play(result.events ?? result.notes)}>{isPlaying ? "停止する" : "再生する"}</button></section>
    <section className="personality-section" aria-labelledby="personality-heading"><div><p className="eyebrow">YOUR SOUND PROFILE</p><h2 id="personality-heading">回答から見つけた、5つの個性</h2><p>数値は診断結果ではなく、今回のコード進行をつくるための音の材料です。</p></div><div className="trait-list">{Object.entries(result.personalityFeatures).map(([trait, value]) => <div className="trait" key={trait}><div className="trait-copy"><span>{personalityLabels[trait] ?? trait}</span><strong>{Math.round(value * 100)}</strong></div><div className="trait-track" role="meter" aria-label={personalityLabels[trait] ?? trait} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(value * 100)}><span style={{ width: `${value * 100}%` }} /></div></div>)}</div></section>
    <section className="adjust-section"><h2>少し雰囲気を変える</h2><div className="chip-row"><button onClick={() => onAdjust("brighter")}>もっと明るく</button><button onClick={() => onAdjust("surprising")}>もっと意外に</button><button onClick={() => onAdjust("calmer")}>もっと穏やかに</button></div></section>
    <details className="theory"><summary>音楽理論を見る</summary><div className="theory-body"><p>Key: {result.key} / Mode: {result.mode} / Tempo: {result.tempo} BPM</p><ol>{result.chords.map((chord, index) => { const explanation = result.explanation.find((item) => item.index === index); return <li key={`${chord}-theory-${index}`}><strong>{chord}</strong><span>{result.functionalHarmony[index] ?? "—"}{result.degrees?.[index] ? ` / ${result.degrees[index]}` : ""}</span>{explanation && <p>{explanation.reason}</p>}</li>; })}</ol>
      {result.musicReasons && <><h3>どの個性がどの響きに反映されたか</h3><ul>{result.musicReasons.map((reason) => <li key={reason.axis}><strong>{reason.label}</strong><span>{reason.effect}</span><p>{reason.contributions.filter((part) => part.delta !== 0).map((part) => `${personalityLabels[part.trait] ?? part.label} ${part.delta > 0 ? "+" : "−"}${Math.abs(part.delta).toFixed(2)}`).join("、") || "標準"}{reason.adjust ? `、ボタン ${reason.adjust > 0 ? "+" : "−"}${Math.abs(reason.adjust).toFixed(2)}` : ""}</p></li>)}</ul></>}
    </div></details>
    <p className="disclaimer">{result.disclaimer}</p><button className="text-button centered" onClick={onRestart}>最初からやり直す</button>
  </div></main>;
}
