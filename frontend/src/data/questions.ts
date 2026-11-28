import type { QuestionId } from "@/types/api";

export type PersonalityTrait =
  | "openness"
  | "extraversion"
  | "conscientiousness"
  | "agreeableness"
  | "emotionalStability";

export type Question = {
  id: QuestionId;
  text: string;
  trait: PersonalityTrait;
  reversed?: boolean;
};

export const questions: Question[] = [
  { id: "q1", text: "新しい考え方や未知の体験に惹かれる", trait: "openness" },
  { id: "q2", text: "音楽や物語の細かなニュアンスを味わうのが好きだ", trait: "openness" },
  { id: "q3", text: "予想外の展開より、慣れたやり方を選びたい", trait: "openness", reversed: true },
  { id: "q4", text: "大勢の人と過ごすとエネルギーが湧く", trait: "extraversion" },
  { id: "q5", text: "初対面の人にも自分から話しかけられる", trait: "extraversion" },
  { id: "q6", text: "にぎやかな時間の後は、一人で長く休みたくなる", trait: "extraversion", reversed: true },
  { id: "q7", text: "予定や順序が整っていると安心する", trait: "conscientiousness" },
  { id: "q8", text: "やるべきことを終えてから休むことが多い", trait: "conscientiousness" },
  { id: "q9", text: "計画より、そのときの気分を優先することが多い", trait: "conscientiousness", reversed: true },
  { id: "q10", text: "人の感情や空気の変化によく気づく", trait: "agreeableness" },
  { id: "q11", text: "意見が違っても、相手が納得できる着地点を探す", trait: "agreeableness" },
  { id: "q12", text: "衝突しても、自分の考えを通すことを優先する", trait: "agreeableness", reversed: true },
  { id: "q13", text: "嫌なことがあっても、気持ちを切り替えるのが早い", trait: "emotionalStability" },
  { id: "q14", text: "プレッシャーがかかっても比較的落ち着いていられる", trait: "emotionalStability" },
  { id: "q15", text: "小さな変化でも、先のことが心配になりやすい", trait: "emotionalStability", reversed: true },
];
