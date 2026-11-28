"""notes（1コード = 1つの和音）→ events（実際に鳴らす音の並び）

活動性で弾き方を変える:
  0.4以下  分散和音。低音のあと上の音を8分音符で上がって下がる。音はコードの終わりまで響かせる
  0.6以上  拍ごとにコード全体を短く刻む。1拍目を強く
  その間   今までどおり和音をそのまま伸ばす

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
STAB_LENGTH = 0.6    # 刻むときの1音の長さ（拍に対する割合）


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


def _arpeggio(note: dict, index: int, step: float, is_last: bool) -> list[dict]:
    start, end = note["time"], note["time"] + note["duration"]
    bass, upper = note["midi"][0], note["midi"][1:]
    if is_last:
        # 最後は下から1回ずつ鳴らして、そのまま響かせる
        order = upper
    else:
        slots = round(note["duration"] / step)
        order = _arpeggio_order(upper, slots - 1)

    times = [start + step * (k + 1) for k in range(len(order))]
    events = [_event(start, end - start, [bass], VEL_BASS, index)]
    for k, (t, m) in enumerate(zip(times, order)):
        # 同じ音をもう一度鳴らすところまで響かせる（重ねて鳴らすと音が濁るため）
        nxt = next((times[j] for j in range(k + 1, len(order)) if order[j] == m), end)
        events.append(_event(t, nxt - t, [m], VEL_ARPEGGIO, index))
    return events


def _beat(note: dict, index: int, beat: float, is_last: bool) -> list[dict]:
    if is_last:
        return [_event(note["time"], note["duration"], note["midi"], VEL_DOWNBEAT, index)]
    count = round(note["duration"] / beat)
    return [
        _event(note["time"] + beat * k, beat * STAB_LENGTH, note["midi"],
               VEL_DOWNBEAT if k == 0 else VEL_OFFBEAT, index)
        for k in range(count)
    ]


def make_events(notes: list[dict], tempo: int, arousal: float) -> list[dict]:
    style = play_style(arousal)
    beat = 60 / tempo
    events = []
    for i, note in enumerate(notes):
        is_last = i == len(notes) - 1
        if style == "arpeggio":
            events += _arpeggio(note, i, beat / 2, is_last)
        elif style == "beat":
            events += _beat(note, i, beat, is_last)
        else:
            events.append(_event(note["time"], note["duration"], note["midi"], VEL_HELD, i))
    return events
