import { AppHeader } from "./app-header";

type Props = { value: string; onChange: (value: string) => void; onSubmit: () => void; onBack: () => void };
export function FreeTextScreen({ value, onChange, onSubmit, onBack }: Props) {
  return <main className="app-screen"><AppHeader /><section className="shell question-shell"><div className="progress-copy"><span>QUESTION</span><span>15 / 15</span></div><div className="progress-track complete-progress" role="progressbar" aria-label="質問はすべて回答済み" aria-valuemin={1} aria-valuemax={15} aria-valuenow={15}><span /></div><section className="question-card"><p className="eyebrow">OPTIONAL</p><h1>自分を風景に例えるなら？</h1><p className="supporting">空欄のままでも作れます。200文字以内で自由にどうぞ。</p><textarea value={value} maxLength={200} onChange={(event) => onChange(event.target.value)} placeholder="例：夕方の静かな海" /><div className="character-count">{value.length} / 200</div><div className="question-actions"><button className="text-button" onClick={onBack}>← 戻る</button><button className="primary-button next-button" onClick={onSubmit}>コードを生成する <span aria-hidden="true">→</span></button></div></section></section></main>;
}
