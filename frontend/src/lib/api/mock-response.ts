import { questions, type PersonalityTrait } from "@/data/questions";
import type { Adjustment, GenerateRequest, GenerateResponse } from "@/types/api";

type Progression = Pick<GenerateResponse, "chords" | "functionalHarmony" | "key" | "mode" | "tempo"> & { notes: number[][] };

const progressions: Record<"bright" | "deep" | "calm" | "surprising", Progression> = {
  bright: {
    key: "D", mode: "major", tempo: 104,
    functionalHarmony: ["T", "S", "Tp", "D", "S", "T"],
    chords: ["Dmaj7", "Gmaj7", "Bm7", "A7", "G6", "Dadd9"],
    notes: [[38, 57, 61, 66], [43, 59, 62, 66], [47, 57, 62, 66], [45, 55, 61, 64], [43, 55, 59, 64], [38, 57, 61, 64]],
  },
  deep: {
    key: "C", mode: "major", tempo: 76,
    functionalHarmony: ["T", "Tp", "S", "Sm", "D", "T"],
    chords: ["Cmaj7", "Em7", "Fmaj7", "Fm6", "G7", "Cmaj9"],
    notes: [[36, 55, 59, 64], [40, 55, 59, 62], [41, 57, 60, 64], [41, 56, 60, 62], [43, 53, 59, 62], [36, 52, 55, 59, 62]],
  },
  calm: {
    key: "F", mode: "major", tempo: 66,
    functionalHarmony: ["T", "S", "Tp", "S", "D", "T"],
    chords: ["Fmaj7", "Bbmaj7", "Dm7", "Gm7", "C7sus4", "Fmaj9"],
    notes: [[41, 57, 60, 64], [46, 57, 62, 65], [38, 57, 60, 65], [43, 58, 62, 65], [36, 55, 58, 65], [41, 55, 57, 60, 64]],
  },
  surprising: {
    key: "A", mode: "minor", tempo: 88,
    functionalHarmony: ["T", "Sp", "D", "Sm", "Tp", "T"],
    chords: ["Am9", "Dm9", "E7alt", "Bbmaj7", "Cmaj7", "Am6"],
    notes: [[45, 55, 59, 60, 64], [38, 53, 57, 60, 64], [40, 56, 62, 65], [46, 57, 62, 65], [36, 55, 59, 64], [45, 54, 57, 60, 64]],
  },
};

const traitLabels: Record<PersonalityTrait, string> = {
  openness: "好奇心",
  extraversion: "社交性",
  conscientiousness: "整然さ",
  agreeableness: "共感性",
  emotionalStability: "しなやかさ",
};

function scoreTraits(answers: GenerateRequest["answers"]): Record<PersonalityTrait, number> {
  const totals: Record<PersonalityTrait, number[]> = {
    openness: [],
    extraversion: [],
    conscientiousness: [],
    agreeableness: [],
    emotionalStability: [],
  };
  for (const question of questions) {
    const answer = answers[question.id] ?? 3;
    totals[question.trait].push(((question.reversed ? 6 - answer : answer) - 1) / 4);
  }
  return Object.fromEntries(Object.entries(totals).map(([trait, values]) => [trait, values.reduce((sum, value) => sum + value, 0) / values.length])) as Record<PersonalityTrait, number>;
}

function selectProgression(traits: Record<PersonalityTrait, number>, adjustment: Adjustment | null) {
  if (adjustment === "brighter") return "bright";
  if (adjustment === "surprising") return "surprising";
  if (adjustment === "calmer") return "calm";
  if (traits.openness >= 0.68) return "surprising";
  if (traits.extraversion >= 0.62) return "bright";
  if (traits.emotionalStability >= 0.62 || traits.agreeableness >= 0.68) return "calm";
  return "deep";
}

export function createMockResponse(request: GenerateRequest): GenerateResponse {
  const traits = scoreTraits(request.answers);
  const progressionKey = selectProgression(traits, request.adjust);
  const progression = progressions[progressionKey];
  const duration = Number((240 / progression.tempo).toFixed(2));
  const strongestTrait = (Object.entries(traits) as [PersonalityTrait, number][]).sort((a, b) => b[1] - a[1])[0][0];
  const titles = { bright: "陽だまりの案内人", deep: "静かな観察者", calm: "やわらかな調律者", surprising: "境界を歩く探究者" };
  const moods = { bright: "前へ進む明るさ", deep: "余白のある深さ", calm: "人を包む穏やかさ", surprising: "予想外を楽しむ感性" };
  const notes = progression.notes.map((midi, index) => ({ time: Number((index * duration).toFixed(2)), duration, midi }));

  return {
    title: titles[progressionKey],
    summary: `${traitLabels[strongestTrait]}が印象的なあなたへ。${moods[progressionKey]}を、6つの響きにしました。`,
    personalityFeatures: traits,
    musicFeatures: {
      arousal: (traits.extraversion + (1 - traits.agreeableness) * 0.35) / 1.35,
      valence: (traits.extraversion + traits.emotionalStability) / 2,
      depth: (traits.openness + traits.agreeableness) / 2,
      stability: (traits.conscientiousness + traits.emotionalStability) / 2,
      novelty: (traits.openness + (1 - traits.conscientiousness)) / 2,
    },
    ...progression,
    notes,
    events: notes.map((note, index) => ({ ...note, velocity: 0.75, index })),
    explanation: progression.chords.map((chord, index) => ({
      index,
      chord,
      reason: index === 0 ? "あなたの音の中心になる響きです" : index === progression.chords.length - 1 ? "最後は余韻を残しながら、自分の場所へ戻ります" : `${moods[progressionKey]}を感じられるように選びました`,
    })),
    disclaimer: "性格を正確に診断するものではありません。あなたの回答から着想した音です。",
    usedAI: false,
    ai: request.ai ?? { freeText: null, instruction: null },
    adjust: request.adjust,
    seed: request.seed ?? Date.now(),
  };
}
