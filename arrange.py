"""notes（1コード = 1つの和音）→ events（実際に鳴らす音の並び）

活動性で弾き方を変える:
  0.4以下  分散和音。低音のあと上の音を8分音符で上がって下がる。音はコードの終わりまで響かせる
  0.6以上  拍ごとにコード全体を短く刻む。1拍目を強く
  その間   今までどおり和音をそのまま伸ばす

終わり方（全員）:
  最後の2コードは notes の時点でゆっくりになっている（拍の長さも、コードの長さに合わせて伸ばす）
  最後の和音は下から1音ずつ順に鳴らして、全部の音を最後まで伸ばす

2拍ごとに切り替わる人（活動性が高い人）は、曲が短くなりすぎないように進行を2回弾く。
1回目は同じ速さのまま通し、2回目（= notes の時間）で終わる。

notes から決まった計算で作るだけで、乱数は使わない。
（乱数を使うと harmony.generate と乱数の順番がずれて、同じ seed でも別の曲になってしまう）
"""

ARPEGGIO_MAX = 0.4   # 「もっと穏やかに」は活動性を必ず 0.4 以下にするので、押すと分散和音になる
BEAT_MIN = 0.6

VEL_BASS = 0.7
VEL_ARPEGGIO = 0.5
VEL_HELD = 0.75
VEL_DOWNBEAT = 0.9
VEL_OFFBEAT = 0.65
VEL_ROLL = 0.6
STAB_LENGTH = 0.6    # 刻むときの1音の長さ（拍に対する割合）
ROLL_STEP = 0.25     # 最後の和音を下から鳴らすときの間隔（拍に対する割合 = 16分音符）
REPEAT_IF_BEATS = 2  # 1コードがこの拍数の人は、進行を2回弾く


def play_style(arousal: float) -> str:
    if arousal <= ARPEGGIO_MAX:
        return "arpeggio"
    if arousal >= BEAT_MIN:
        return "beat"
    return "held"


def _event(time: float, duration: float, midi: list[int], velocity: float, index: int) -> dict:
    return {"time": round(time, 3), "duration": round(duration, 3), "midi": midi,
            "velocity": velocity, "index": index}


def _arpeggio_order(upper: list[int], slots: int) -> list[int]:
    """上がって下がる順番で slots 個並べる。例: [a, b, c] → a b c b a b c ..."""
    cycle = upper + upper[-2:0:-1]
    return [cycle[k % len(cycle)] for k in range(slots)]


def _arpeggio(note: dict, index: int, beats: int) -> list[dict]:
    start, end = note["time"], note["time"] + note["duration"]
    step = note["duration"] / (beats * 2)   # 8分音符。ゆっくりになったコードでは間隔も伸びる
    bass, upper = note["midi"][0], note["midi"][1:]
    order = _arpeggio_order(upper, beats * 2 - 1)
    times = [start + step * (k + 1) for k in range(len(order))]
    events = [_event(start, end - start, [bass], VEL_BASS, index)]
    for k, (t, m) in enumerate(zip(times, order)):
        # 同じ音をもう一度鳴らすところまで響かせる（重ねて鳴らすと音が濁るため）
        nxt = next((times[j] for j in range(k + 1, len(order)) if order[j] == m), end)
        events.append(_event(t, nxt - t, [m], VEL_ARPEGGIO, index))
    return events


def _beat(note: dict, index: int, beats: int) -> list[dict]:
    beat = note["duration"] / beats
    return [
        _event(note["time"] + beat * k, beat * STAB_LENGTH, note["midi"],
               VEL_DOWNBEAT if k == 0 else VEL_OFFBEAT, index)
        for k in range(beats)
    ]


def _rolled(note: dict, index: int, step: float) -> list[dict]:
    """下から1音ずつ鳴らして、全部の音を最後まで伸ばす。"""
    start, end = note["time"], note["time"] + note["duration"]
    return [
        _event(start + step * k, end - (start + step * k), [m], VEL_BASS if k == 0 else VEL_ROLL, index)
        for k, m in enumerate(sorted(note["midi"]))
    ]


def _play(notes: list[dict], style: str, beats: int, roll_step: float, is_ending: bool) -> list[dict]:
    events = []
    for i, note in enumerate(notes):
        if is_ending and i == len(notes) - 1:
            events += _rolled(note, i, roll_step)
        elif style == "arpeggio":
            events += _arpeggio(note, i, beats)
        elif style == "beat":
            events += _beat(note, i, beats)
        else:
            events.append(_event(note["time"], note["duration"], note["midi"], VEL_HELD, i))
    return events


def make_events(notes: list[dict], tempo: int, beats_per_chord: int, arousal: float) -> list[dict]:
    style = play_style(arousal)
    beat = 60 / tempo
    events, offset = [], 0.0
    if beats_per_chord == REPEAT_IF_BEATS:
        # 1回目: ゆっくりせず、最後の主和音も伸ばさずに2回目へつなぐ
        length = beats_per_chord * beat
        first = [{"time": i * length, "duration": length, "midi": n["midi"]} for i, n in enumerate(notes)]
        events += _play(first, style, beats_per_chord, beat * ROLL_STEP, is_ending=False)
        offset = len(notes) * length
    last = [{"time": n["time"] + offset, "duration": n["duration"], "midi": n["midi"]} for n in notes]
    events += _play(last, style, beats_per_chord, beat * ROLL_STEP, is_ending=True)
    return events
