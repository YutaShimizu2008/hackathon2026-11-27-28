import type { Question } from "@/data/questions";
import type { Rating } from "@/types/api";
import { AppHeader } from "./app-header";
type Props = { question: Question; index: number; total: number; value?: Rating; onAnswer: (rating: Rating) => void; onNext: () => void; onBack: () => void };
const labels = ["全く当てはまらない", "あまり当てはまらない", "どちらともいえない", "やや当てはまる", "とても当てはまる"];
export function QuestionScreen({ question, index, total, value, onAnswer, onNext, onBack }: Props) {
  const section = Math.floor(index / 3) + 1;
  return <main className="app-screen"><AppHeader /><section className="shell question-shell"><div className="progress-copy"><span>QUESTION</span><span>{String(index + 1).padStart(2, "0")} / {total}</span></div><div className="progress-track" role="progressbar" aria-label="質問の進み具合" aria-valuemin={1} aria-valuemax={total} aria-valuenow={index + 1}><span style={{ width: `${((index + 1) / total) * 100}%` }} /></div><section className="question-card"><p className="eyebrow">PART {section}</p><h1>{question.text}</h1><p className="question-hint">直感に近いものを選んでください。</p><div className="rating-grid" role="radiogroup" aria-label="当てはまる度合い">{labels.map((label, optionIndex) => { const rating = (optionIndex + 1) as Rating; return <button key={rating} role="radio" className={value === rating ? "rating selected" : "rating"} onClick={() => onAnswer(rating)} aria-checked={value === rating}><strong>{rating}</strong><span>{label}</span></button>; })}</div><div className="question-actions"><button className="text-button" onClick={onBack}>← 戻る</button><button className="primary-button next-button" onClick={onNext} disabled={!value}>次の質問へ <span aria-hidden="true">→</span></button></div></section></section></main>;
}
