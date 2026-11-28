"use client";
import { useState } from "react";
import { questions } from "@/data/questions";
import { generateChord } from "@/lib/api/generate-chord";
import type { Adjustment, GenerateResponse, QuestionId, Rating } from "@/types/api";
import { FreeTextScreen } from "./components/free-text-screen";
import { LandingScreen } from "./components/landing-screen";
import { LoadingScreen } from "./components/loading-screen";
import { QuestionScreen } from "./components/question-screen";
import { ResultScreen } from "./components/result-screen";
type Stage = "landing" | "questions" | "freeText" | "loading" | "result";
export function PersonalChordApp() {
  const [stage, setStage] = useState<Stage>("landing");
  const [questionIndex, setQuestionIndex] = useState(0);
  const [answers, setAnswers] = useState<Partial<Record<QuestionId, Rating>>>({});
  const [freeText, setFreeText] = useState("");
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const runGeneration = async (adjust: Adjustment | null = null) => {
    setStage("loading"); setError(null);
    try {
      const completeAnswers = Object.fromEntries(questions.map(({ id }) => [id, answers[id] ?? 3])) as Record<QuestionId, Rating>;
      const nextResult = await generateChord({ answers: completeAnswers, freeText: freeText.trim() || null, seed: adjust ? result?.seed ?? null : null, adjust });
      setResult(nextResult); setStage("result");
    } catch (reason) { setError(reason instanceof Error ? reason.message : "エラーが発生しました。"); setStage("freeText"); }
  };
  const answerQuestion = (rating: Rating) => {
    const current = questions[questionIndex];
    setAnswers((previous) => ({ ...previous, [current.id]: rating }));
  };
  const goToNextQuestion = () => {
    if (!answers[questions[questionIndex].id]) return;
    if (questionIndex === questions.length - 1) setStage("freeText");
    else setQuestionIndex((index) => index + 1);
  };
  if (stage === "landing") return <LandingScreen onStart={() => setStage("questions")} />;
  if (stage === "questions") return <QuestionScreen question={questions[questionIndex]} index={questionIndex} total={questions.length} value={answers[questions[questionIndex].id]} onAnswer={answerQuestion} onNext={goToNextQuestion} onBack={() => questionIndex === 0 ? setStage("landing") : setQuestionIndex((index) => index - 1)} />;
  if (stage === "freeText") return <><FreeTextScreen value={freeText} onChange={setFreeText} onSubmit={() => void runGeneration()} onBack={() => { setQuestionIndex(questions.length - 1); setStage("questions"); }} />{error && <p className="error-message" role="alert">{error}</p>}</>;
  if (stage === "loading") return <LoadingScreen />;
  if (result) return <ResultScreen result={result} onAdjust={(adjustment) => void runGeneration(adjustment)} onRestart={() => { setStage("landing"); setQuestionIndex(0); setAnswers({}); setFreeText(""); setResult(null); }} />;
  return null;
}
