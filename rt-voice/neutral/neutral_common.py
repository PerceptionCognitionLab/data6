import csv
import random
from collections import Counter
from types import SimpleNamespace

from psychopy import visual, core, event, sound

# ---------------- settings ----------------
COLORS = ["red", "green", "blue", "yellow"]          # all colours in the study
COLOR_RGB = {"red": (235, 45, 45), "green": (40, 190, 70),
             "blue": (70, 120, 255), "yellow": (240, 215, 30)}
KEYS = ["f", "j", "d", "k"]      # 2 colours -> F J, 4 colours -> F J D K
SET_SIZES = [2, 4]
STIM_TEXT = "#####"

# Sequence: 1 first trial + 100 transitions. Repeats are fixed at chance:
#   2 colours: 50 repeat / 50 alternate;  4 colours: 25 repeat / 75 alternate.
TRIALS_PER_BLOCK = 101
COLOR_COUNT_TOL = 3              # each colour within +-3 of its expected count per block
ALT_CELL_MIN, ALT_CELL_MAX = 3, 10   # 4 colours: each of the 12 "X -> Y" alternations (expected ~6)

PRACTICE_TRIALS = 8
PRACTICE_PASS = 7                # correct out of PRACTICE_TRIALS
MAX_PRACTICE_ROUNDS = 4

FIXATION = 0.5
RESPONSE_WINDOW = 2.0            # response must start within this (s)
NO_RESPONSE_END = 2.5            # trial ends here if nothing was detected
KEYBOARD_EXTRA_DELAY = 0.40      # stimulus stays on this long after a key press (to match
                                 # the time Vosk needs to recognise a word)
RSI = 1.30                       # response onset -> next stimulus onset, same in both modalities
MIN_ITI = 0.05                   # shortest blank between trial end and next fixation
NO_RESPONSE_ITI = 0.35           # blank after a trial without a response
SAVE_MARGIN = 0.04               # stop collecting audio this long before the ITI ends, to write the WAV
FRAME = 1 / 165                  # screen frame (s); flips are requested half a frame early so the
                                 # fixation and the stimulus land on time (set to your refresh rate)

CSV_FIELDNAMES = ["modality", "set_size", "block", "trial", "color", "target_key",
                  "transition", "responded", "response", "correct", "rt_ms",
                  "end_lag_ms", "rsi_ms", "iti_ms", "recognized_text", "audio_file",
                  "stim_in_audio_ms"]

INSTRUCTIONS = {
    "manual": "Press the key for the COLOR of the symbols as fast and as accurately as you can.",
    "voice": "Say the COLOR of the symbols out loud as fast and as accurately as you can.\n"
             "Say the color word once.",
}


def rgb(color):
    return [v / 127.5 - 1 for v in COLOR_RGB[color]]


# ---------------- participant setup ----------------
def setup_participant(pid):
    """Colour->key map and block order, both fixed by the pid.
    12 blocks: A(sizes) B(sizes) | B(reversed) A(reversed) | A(sizes) B(sizes),
    so each modality x set-size condition is run 3 times.
    A = voice for odd pids, manual for even pids; size order flips with (pid // 2) % 2."""
    pid = int(pid)
    rng = random.Random(pid)
    colors = COLORS[:]
    rng.shuffle(colors)                       # colors[:2] are used in the 2-colour blocks
    key_map = dict(zip(colors, KEYS))         # colour -> key
    a, b = ("manual", "voice") if pid % 2 == 0 else ("voice", "manual")
    sizes = SET_SIZES if (pid // 2) % 2 == 0 else SET_SIZES[::-1]
    rev = sizes[::-1]
    order = ([(a, n) for n in sizes] + [(b, n) for n in sizes]
             + [(b, n) for n in rev] + [(a, n) for n in rev]
             + [(a, n) for n in sizes] + [(b, n) for n in sizes])
    return colors, key_map, order, rng


def build_trials(colors, rng):
    """Colour sequence for one block (TRIALS_PER_BLOCK trials).
    Exactly round(100 / n_colours) repeats among the 100 transitions (chance level),
    alternations go to one of the other colours with equal probability.
    Rejected and redrawn if colour counts or (4 colours) alternation pairs are unbalanced.
    Run lengths are left free, as in a random sequence."""
    n = TRIALS_PER_BLOCK
    k = len(colors)
    n_trans = n - 1
    n_rep = round(n_trans / k)
    expected = n / k
    for _ in range(200000):
        repeats = [True] * n_rep + [False] * (n_trans - n_rep)
        rng.shuffle(repeats)
        seq = [rng.choice(colors)]
        for rep in repeats:
            seq.append(seq[-1] if rep else rng.choice([c for c in colors if c != seq[-1]]))
        if max(abs(seq.count(c) - expected) for c in colors) > COLOR_COUNT_TOL:
            continue
        if k > 2:
            pairs = Counter((x, y) for x, y in zip(seq, seq[1:]) if x != y)
            cells = [pairs.get((x, y), 0) for x in colors for y in colors if x != y]
            if min(cells) < ALT_CELL_MIN or max(cells) > ALT_CELL_MAX:
                continue
        return seq
    raise RuntimeError("could not build a balanced sequence; loosen the constraints")


# ---------------- screens ----------------
def make_stims(win):
    return SimpleNamespace(
        stim=visual.TextStim(win, STIM_TEXT, height=0.2, font="Arial", bold=True),
        fixation=visual.TextStim(win, "+", height=0.08),
        tones=dict(correct=sound.Sound(880, secs=0.15), wrong=sound.Sound(220, secs=0.15),
                   none=sound.Sound(140, secs=0.15)))


def show(win, text, mapping=()):
    """Text, optional coloured mapping lines, wait for SPACE."""
    visual.TextStim(win, text, pos=(0, 0.22), height=0.035, wrapWidth=1.4).draw()
    for i, (label, color) in enumerate(mapping):
        visual.TextStim(win, label, pos=(0, -0.02 - 0.07 * i), height=0.05,
                        color=rgb(color), bold=True).draw()
    visual.TextStim(win, "Press SPACE to continue.", pos=(0, -0.4), height=0.03).draw()
    win.flip()
    if "escape" in event.waitKeys(keyList=["space", "escape"]):
        core.quit()


def mapping_lines(modality, colors, key_map):
    if modality == "manual":                  # left to right on the keyboard: D F J K
        by_key = {key_map[c]: c for c in colors}
        return [(f"{k.upper()} = {by_key[k]}", by_key[k]) for k in "dfjk" if k in by_key]
    return [(c, c) for c in colors]


# ---------------- one trial ----------------
def run_trial(win, S, mod, color, tag):
    S.fixation.draw()
    win.flip()
    fix_on = core.getTime()
    mod.begin(win)                            # clear keys / new recogniser; audio starts here
    core.wait(max(0.0, fix_on + FIXATION - FRAME / 2 - core.getTime()))

    S.stim.setColor(rgb(color))
    S.stim.draw()
    win.flip()
    t0 = core.getTime()                       # stimulus onset; RT is measured from here

    resp = None
    while resp is None and core.getTime() - t0 < NO_RESPONSE_END:
        resp = mod.check(t0)                  # None until a response is complete
        if event.getKeys(["escape"]):
            core.quit()
        core.wait(0.001, hogCPUperiod=0)

    if resp is not None:                      # keyboard only: wait extra_delay after the press
        core.wait(max(0.0, t0 + resp["rt"] / 1000 + mod.extra_delay - core.getTime()))
    win.flip()                                # stimulus off = end of the trial
    t_end = core.getTime()

    correct = resp is not None and resp["color"] == color
    S.tones["none" if resp is None else "correct" if correct else "wrong"].play()

    # Fixed RSI: the next stimulus comes RSI after the response onset, so the next
    # fixation has to start RSI - FIXATION after it. If the trial ended too late for
    # that (slow recognition), keep at least MIN_ITI; the real RSI is saved in rsi_ms.
    if resp is not None:
        iti_end = max(t0 + resp["rt"] / 1000 + RSI - FIXATION, t_end + MIN_ITI)
    else:
        iti_end = t_end + NO_RESPONSE_ITI
    while core.getTime() < iti_end - SAVE_MARGIN:   # keep recording through the blank
        mod.collect()
        if event.getKeys(["escape"]):
            core.quit()
        core.wait(0.002, hogCPUperiod=0)
    extra = mod.after(tag)                    # voice: write the WAV, recognised text
    core.wait(max(0.0, iti_end - FRAME / 2 - core.getTime()))
    return dict(resp=resp, correct=correct, t0=t0, t_end=t_end, iti=iti_end - t_end, extra=extra)


# ---------------- blocks ----------------
def write_header(path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, CSV_FIELDNAMES).writeheader()


def run_block(win, S, mod, block_num, colors, key_map, rng, path):
    prev_color = prev_resp_time = None
    lags, rsis = [], []
    for i, color in enumerate(build_trials(colors, rng), start=1):
        r = run_trial(win, S, mod, color, f"b{block_num}_t{i}")
        resp = r["resp"]
        rt = resp["rt"] if resp else None
        rsi = round((r["t0"] - prev_resp_time) * 1000, 1) if prev_resp_time else ""
        row = dict(modality=mod.name, set_size=len(colors), block=block_num, trial=i,
                   color=color, target_key=key_map[color],
                   transition=("first" if prev_color is None
                               else "repeat" if color == prev_color else "alternate"),
                   responded=resp is not None, response=resp["response"] if resp else "",
                   correct=r["correct"], rt_ms=round(rt, 1) if resp else "",
                   end_lag_ms=round((r["t_end"] - r["t0"]) * 1000 - rt, 1) if resp else "",
                   rsi_ms=rsi, iti_ms=round(r["iti"] * 1000, 1), **r["extra"])
        with open(path, "a", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, CSV_FIELDNAMES).writerow(row)
        if resp:
            lags.append(row["end_lag_ms"])
        if rsi != "":
            rsis.append(rsi)
        prev_color = color
        prev_resp_time = r["t0"] + rt / 1000 if resp else None
    if lags and rsis:
        lags.sort()
        rsis.sort()
        print(f"[{mod.name}] block {block_num}: median end lag {lags[len(lags) // 2]:.0f} ms, "
              f"RSI median {rsis[len(rsis) // 2]:.0f} ms (max {rsis[-1]:.0f}), target {RSI * 1000:.0f} ms")


def run_practice(win, S, mod, colors, key_map, rng):
    """Rounds of PRACTICE_TRIALS (not saved to the CSV). Pass = PRACTICE_PASS correct."""
    for rnd in range(MAX_PRACTICE_ROUNDS):
        seq = (colors * PRACTICE_TRIALS)[:PRACTICE_TRIALS]
        rng.shuffle(seq)
        n_correct = sum(run_trial(win, S, mod, c, f"practice{rnd + 1}_t{j}")["correct"]
                        for j, c in enumerate(seq, start=1))
        if n_correct >= PRACTICE_PASS:
            show(win, f"Practice complete ({n_correct} of {PRACTICE_TRIALS} correct).\n\n"
                      f"The real block starts next.")
            return True
        show(win, f"{n_correct} of {PRACTICE_TRIALS} correct (need {PRACTICE_PASS}).\n\n"
                  f"Let's practice once more.", mapping_lines(mod.name, colors, key_map))
    return False
