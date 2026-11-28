"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ChordEvent } from "@/types/api";

// 録音したピアノの音（Salamander Grand Piano / Alexander Holm / CC BY 3.0）。
// 短3度ごとに収録されていて、その間の音は近い音の高さを変えて鳴らす。
const PIANO_SAMPLES: Record<string, string> = {
  A1: "A1.mp3", C2: "C2.mp3", "D#2": "Ds2.mp3", "F#2": "Fs2.mp3",
  A2: "A2.mp3", C3: "C3.mp3", "D#3": "Ds3.mp3", "F#3": "Fs3.mp3",
  A3: "A3.mp3", C4: "C4.mp3", "D#4": "Ds4.mp3", "F#4": "Fs4.mp3",
  A4: "A4.mp3", C5: "C5.mp3", "D#5": "Ds5.mp3", "F#5": "Fs5.mp3",
  A5: "A5.mp3", C6: "C6.mp3",
};

type Instrument = import("tone").Sampler | import("tone").PolySynth;

export function useChordPlayer() {
  const instrumentRef = useRef<Instrument | null>(null);
  const loadingRef = useRef<Promise<Instrument> | null>(null);
  const timersRef = useRef<ReturnType<typeof setTimeout>[]>([]);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [activeChordIndex, setActiveChordIndex] = useState<number | null>(null);

  // ピアノの音を1回だけ読み込む。読み込めなかったときは、柔らかい音色のシンセで鳴らす
  const loadInstrument = useCallback(() => {
    if (!loadingRef.current) {
      loadingRef.current = (async () => {
        const Tone = await import("tone");
        const reverb = new Tone.Reverb({ decay: 2.2, wet: 0.18 }).toDestination();
        let instrument: Instrument;
        try {
          instrument = await new Promise<import("tone").Sampler>((resolve, reject) => {
            const sampler = new Tone.Sampler({
              urls: PIANO_SAMPLES, baseUrl: "/audio/piano/", release: 1.2,
              onload: () => resolve(sampler), onerror: reject,
            });
          });
          instrument.volume.value = -6;
        } catch {
          instrument = new Tone.PolySynth(Tone.FMSynth, {
            harmonicity: 2, modulationIndex: 1.2,
            envelope: { attack: 0.01, decay: 1.2, sustain: 0.15, release: 1.4 },
            modulationEnvelope: { attack: 0.01, decay: 0.5, sustain: 0.1, release: 0.8 },
          });
          instrument.volume.value = -14;
        }
        instrument.connect(reverb);
        instrumentRef.current = instrument;
        return instrument;
      })();
    }
    return loadingRef.current;
  }, []);

  const stop = useCallback(() => {
    timersRef.current.forEach(clearTimeout);
    timersRef.current = [];
    instrumentRef.current?.releaseAll();
    setIsPlaying(false);
    setActiveChordIndex(null);
  }, []);

  const play = useCallback(async (events: ChordEvent[]) => {
    const Tone = await import("tone");
    await Tone.start(); stop();
    setIsLoading(true);
    const instrument = await loadInstrument();
    setIsLoading(false);
    const now = Tone.now() + 0.08;
    events.forEach((event) => instrument.triggerAttackRelease(
      event.midi.map((midi) => Tone.Frequency(midi, "midi").toNote()),
      event.duration, now + event.time, event.velocity,
    ));
    const firstEventByChord = new Map<number, number>();
    events.forEach((event) => {
      if (!firstEventByChord.has(event.index)) firstEventByChord.set(event.index, event.time);
    });
    setIsPlaying(true);
    timersRef.current = Array.from(firstEventByChord, ([index, time]) => setTimeout(() => setActiveChordIndex(index), (time + 0.08) * 1000));
    const end = Math.max(...events.map((event) => event.time + event.duration), 0);
    timersRef.current.push(setTimeout(() => { setIsPlaying(false); setActiveChordIndex(null); }, (end + 0.1) * 1000));
  }, [stop, loadInstrument]);

  // 結果画面を開いた時点で読み込みを始めておく（再生ボタンを押したときに待たせないため）
  useEffect(() => { void loadInstrument(); }, [loadInstrument]);
  useEffect(() => () => {
    stop();
    instrumentRef.current?.dispose();
    instrumentRef.current = null;
    loadingRef.current = null;
  }, [stop]);

  return { isPlaying, isLoading, activeChordIndex, play, stop };
}
