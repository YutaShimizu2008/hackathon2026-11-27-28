"use client";

import { useMemo, useState, type CSSProperties, type ReactNode } from "react";
import Image from "next/image";
import styles from "./design-lab.module.css";
import revisions from "./design-lab-revisions.module.css";
import finalStyles from "./design-lab-final.module.css";
import roomStyles from "./illustrated-room.module.css";
import layoutStyles from "./record-layouts.module.css";
import questionStyles from "./question-screen.module.css";
import resultStyles from "./result-flow.module.css";

type PaletteId = "recordShop" | "studio" | "musicCoral" | "streamingGreen" | "whiteCube";
type RecordLayoutId = "half" | "bottom" | "sleeve" | "center" | "corner";
type HeroVisualId = "record" | "roomRecords" | "roomAmps";

const palettes = {
  recordShop: { name: "レコード店・高彩度", colors: ["#A95F40", "#FFF0D5", "#D47A45", "#F02D48"], vars: { bg: "#A95F40", surface: "#FFF0D5", ink: "#281008", muted: "#704024", accent: "#F02D48", onAccent: "#FFFFFF", border: "#D18457" } },
  studio: { name: "Studio Spectrum", colors: ["#0B1020", "#2F6BFF", "#8B5CF6", "#FF8A00"], vars: { bg: "#0B1020", surface: "#151D33", ink: "#F7F8FF", muted: "#B5BED7", accent: "#FF8A00", onAccent: "#1D1100", border: "#344264" } },
  musicCoral: { name: "Music Coral", colors: ["#FFF7F8", "#18181B", "#FA2D55", "#FF7A8F"], vars: { bg: "#FFF7F8", surface: "#FFFFFF", ink: "#18181B", muted: "#68636A", accent: "#FA2D55", onAccent: "#FFFFFF", border: "#F0CDD4" } },
  streamingGreen: { name: "Streaming Green", colors: ["#101010", "#F4F4F4", "#1ED760", "#2A2A2A"], vars: { bg: "#101010", surface: "#191919", ink: "#F4F4F4", muted: "#B7B7B7", accent: "#1ED760", onAccent: "#07150B", border: "#343434" } },
  whiteCube: { name: "ホワイトキューブ", colors: ["#F8F8F5", "#171717", "#B63B2E", "#D9D9D4"], vars: { bg: "#F8F8F5", surface: "#FFFFFF", ink: "#171717", muted: "#666660", accent: "#B63B2E", onAccent: "#FFFFFF", border: "#D9D9D4" } },
} satisfies Record<PaletteId, { name: string; colors: string[]; vars: Record<string, string> }>;

const recordLayouts = {
  half: { name: "Left-Center Vinyl", note: "盤面の中心を左側に置く巨大レコード" },
  bottom: { name: "Bottom-Right Vinyl", note: "右下に大きなレコードだけを斜めに置く" },
  sleeve: { name: "Sleeve Pullout", note: "同寸のジャケットと盤面を横並びで重ねる" },
  center: { name: "Soft Backdrop", note: "薄い盤面をタイトル背景全体に置く" },
  corner: { name: "Jacket & Vinyl", note: "同寸の2枚を小さく重ねて斜めに配置" },
} satisfies Record<RecordLayoutId, { name: string; note: string }>;

const heroVisuals = {
  record: { name: "Graphic Record", note: "盤面とジャケットの構成を比較" },
  roomRecords: { name: "Record Room", note: "棚と壁にレコードを増やした部屋" },
  roomAmps: { name: "Amp Room", note: "アンプとスピーカーを主役にした部屋" },
} satisfies Record<HeroVisualId, { name: string; note: string }>;

function Choice({ selected, onSelect, children }: { selected: boolean; onSelect: () => void; children: ReactNode }) {
  return <button type="button" className={selected ? styles.choiceSelected : styles.choice} aria-pressed={selected} onClick={onSelect}>{children}</button>;
}

function AppHeader() {
  return <header className={`${styles.previewNav} ${revisions.previewNav} ${questionStyles.appHeader}`}><span className={questionStyles.simpleBrand}>PERSONAL CHORD</span><span>ABOUT</span></header>;
}

function LogoMark() {
  return <Image className={layoutStyles.imageLogo} src="/images/logo-groove-serifless-v2.png" alt="PERSONAL CHORD" width={2172} height={724} />;
}

export function DesignLab() {
  const [palette, setPalette] = useState<PaletteId>("recordShop");
  const [recordLayout, setRecordLayout] = useState<RecordLayoutId>("corner");
  const [heroVisual, setHeroVisual] = useState<HeroVisualId>("record");
  const [selectedAnswer, setSelectedAnswer] = useState(2);
  const [radius, setRadius] = useState(8);
  const theme = useMemo(() => ({
    ...Object.fromEntries(Object.entries(palettes[palette].vars).map(([key, value]) => [`--lab-${key}`, value])),
    "--lab-display": "'M PLUS 1p', sans-serif",
    "--lab-body": "'M PLUS 1p', sans-serif",
    "--lab-radius": `${radius}px`,
  }) as CSSProperties, [palette, radius]);

  return <main className={styles.lab}>
    <aside className={styles.controls}>
      <div className={styles.labTitle}><span>PERSONAL CHORD</span><h1>Design Lab</h1><p>組み合わせを変えて、体験全体の空気を比較する。</p></div>
      <fieldset><legend>カラーパレット</legend>{Object.entries(palettes).map(([id, item]) => <Choice key={id} selected={palette === id} onSelect={() => setPalette(id as PaletteId)}><span className={styles.paletteName}><strong>{item.name}</strong><span className={styles.swatches}>{item.colors.map((color) => <i key={color} style={{ background: color }} />)}</span></span></Choice>)}</fieldset>
      <fieldset><legend>レコード配置</legend>{Object.entries(recordLayouts).map(([id, item]) => <Choice key={id} selected={recordLayout === id} onSelect={() => setRecordLayout(id as RecordLayoutId)}><strong>{item.name}</strong><small>{item.note}</small></Choice>)}</fieldset>
      <fieldset><legend>ホーム背景</legend>{Object.entries(heroVisuals).map(([id, item]) => <Choice key={id} selected={heroVisual === id} onSelect={() => setHeroVisual(id as HeroVisualId)}><strong>{item.name}</strong><small>{item.note}</small></Choice>)}</fieldset>
      <fieldset className={styles.sliders}><legend>細部</legend><label>角の丸み <output>{radius}px</output><input type="range" min="0" max="24" step="4" value={radius} onChange={(event) => setRadius(Number(event.target.value))} /></label><p className={revisions.spacingNote}>余白は8px基準。16 / 24 / 32 / 48 / 72pxの固定倍数で構成。</p></fieldset>
    </aside>

    <section className={`${styles.stage} ${revisions.stage}`} aria-label="デザインプレビュー">
      <div className={`${styles.preview} ${revisions.preview} ${styles.hall}`} style={theme}>
        <AppHeader />
        <section className={`${styles.heroPreview} ${revisions.heroPreview} ${finalStyles.heroPreview} ${palette === "recordShop" ? revisions.recordHero : ""} ${heroVisual !== "record" ? roomStyles.roomHero : layoutStyles.recordHero} ${recordLayout === "half" || recordLayout === "center" ? layoutStyles.copyOnVinyl : ""}`}>
          <div className={revisions.heroLogo}><LogoMark /></div><h2>15の質問から、<br />コード進行を作ります。</h2><p>回答の傾向を5つの音楽的な特徴に変換し、あなた向けのコード進行を生成します。</p><button>はじめる <span aria-hidden="true">→</span></button><small>約2分・登録不要</small>
          {palette === "recordShop" && heroVisual === "record" && <div className={`${revisions.recordArtwork} ${layoutStyles.artwork} ${layoutStyles[recordLayout]}`} aria-hidden="true"><div className={revisions.vinyl}><i><span>PERSONAL<br />CHORD</span></i></div><div className={revisions.cover}><span className={layoutStyles.jacketTitle}><small>PERSONAL</small><strong>CHORD</strong></span><small>YOUR SOUND · 2026</small></div></div>}
          {heroVisual !== "record" && <div className={`${roomStyles.illustratedRoom} ${heroVisual === "roomAmps" ? roomStyles.ampVariant : roomStyles.recordVariant}`} aria-hidden="true"><div className={roomStyles.roomSun} /><div className={roomStyles.wallRecords}>{Array.from({ length: 7 }, (_, index) => <i key={index} />)}</div><div className={roomStyles.recordShelf}>{Array.from({ length: 27 }, (_, index) => <i key={index} />)}</div><div className={roomStyles.turntable}><i /></div><div className={roomStyles.speaker}><i /><i /></div><div className={roomStyles.amp}><i /><span /><span /></div><div className={roomStyles.secondAmp}><i /><i /></div><div className={roomStyles.floorRecord}><i /></div></div>}
        </section>
        <section className={`${styles.questionPreview} ${revisions.questionPreview} ${questionStyles.questionScreen}`}><AppHeader /><div className={questionStyles.questionContent}><div className={styles.sectionLabel}><span>QUESTION</span><span>06 / 15</span></div><div className={questionStyles.progressTrack} aria-label="15問中6問目"><span style={{ width: "40%" }} /></div><div className={styles.questionBody}><p>人との過ごし方</p><h2>にぎやかな時間のあと、<br />一人で休みたくなる。</h2><div className={styles.answerRow}>{["当てはまらない", "どちらでもない", "当てはまる"].map((answer, index) => <button key={answer} type="button" className={selectedAnswer === index ? questionStyles.selectedAnswer : ""} aria-pressed={selectedAnswer === index} onClick={() => setSelectedAnswer(index)}>{answer}</button>)}</div><button type="button" className={questionStyles.nextQuestion}>次の質問へ <span aria-hidden="true">→</span></button></div></div></section>
        <section className={`${styles.resultPreview} ${revisions.resultPreview} ${resultStyles.resultScreen}`}><div className={`${styles.resultIntro} ${revisions.resultIntro} ${finalStyles.resultIntro}`}><p className={styles.kicker}>YOUR CHORDS</p><h2>あなたのコード進行</h2><p>15の回答から、落ち着きと変化のバランスを強めに反映しました。</p><button className={styles.playButton}>再生する</button></div><div className={`${styles.chords} ${revisions.chords} ${resultStyles.chordFlow}`} aria-label="1から6へ順に演奏するコード進行">{["Fmaj7", "Am7", "Bbmaj7", "Bbm6", "C7", "Fmaj9"].map((chord, index) => <div key={chord}><span>0{index + 1}</span><strong>{chord}</strong><small>{index === 5 ? "END" : "NEXT"}</small></div>)}</div></section>
      </div>
    </section>
  </main>;
}
