"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ChordEvent } from "@/types/api";
export function useChordPlayer() {
  const synthRef = useRef<import("tone").PolySynth | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const stop = useCallback(() => {
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = null;
    synthRef.current?.releaseAll();
    setIsPlaying(false);
  }, []);
  // events（弾き方つき）があればそれを、なければ notes（和音をそのまま）を渡す
  const play = useCallback(async (notes: ChordEvent[]) => {
    const Tone = await import("tone");
    await Tone.start(); stop();
    const synth = synthRef.current ?? new Tone.PolySynth(Tone.Synth).toDestination();
    synthRef.current = synth;
    const now = Tone.now() + 0.05;
    notes.forEach((note) => synth.triggerAttackRelease(
      note.midi.map((midi) => Tone.Frequency(midi, "midi").toNote()),
      note.duration, now + note.time, note.velocity ?? 0.8,
    ));
    const end = Math.max(...notes.map((note) => note.time + note.duration), 0);
    setIsPlaying(true);
    timerRef.current = setTimeout(() => setIsPlaying(false), (end + 0.1) * 1000);
  }, [stop]);
  useEffect(() => () => { stop(); synthRef.current?.dispose(); }, [stop]);
  return { isPlaying, play, stop };
}
