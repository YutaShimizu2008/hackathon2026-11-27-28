export type QuestionId =
  | "q1" | "q2" | "q3" | "q4" | "q5"
  | "q6" | "q7" | "q8" | "q9" | "q10"
  | "q11" | "q12" | "q13" | "q14" | "q15";
export type Rating = 1 | 2 | 3 | 4 | 5;
export type Adjustment = "brighter" | "surprising" | "calmer";
export type GenerateRequest = { answers: Record<QuestionId, Rating>; freeText: string | null; seed: number | null; adjust: Adjustment | null };
export type ChordNote = { time: number; duration: number; midi: number[] };
// 弾き方つきの音（API側で追加予定）。あればこちらで鳴らす
export type ChordEvent = ChordNote & { velocity?: number; index?: number };
export type ChordExplanation = { index: number; chord: string; reason: string; degree?: string };
export type MusicReason = {
  axis: string; label: string; value: number; effect: string;
  contributions: { trait: string; label: string; delta: number }[];
  adjust: number;
};
export type GenerateResponse = {
  title: string; summary: string;
  personalityFeatures: Record<string, number>; musicFeatures: Record<string, number>;
  key: string; mode: string; tempo: number;
  functionalHarmony: string[]; chords: string[]; notes: ChordNote[];
  explanation: ChordExplanation[]; disclaimer: string; usedAI: boolean; seed: number;
  degrees?: string[];
  musicReasons?: MusicReason[];
  events?: ChordEvent[];
  adjust?: Adjustment | null;
};
