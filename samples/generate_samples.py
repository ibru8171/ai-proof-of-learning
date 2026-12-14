"""Build the two sample draft histories from essay.txt (deterministic).

genuine: written over two sessions, sentence by sentence, with rough versions later rewritten.
pasted:  almost the whole essay appears in a single save after a few minutes.
"""
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
essay = (HERE / "essay.txt").read_text(encoding="utf-8").strip()
paragraphs = essay.split("\n\n")
rng = random.Random(4)
start = datetime(2026, 11, 20, 16, 5)


def save(snaps, t, text):
    snaps.append({"t": (start + t).isoformat(timespec="seconds"), "text": text})


# ---- genuine: build sentence by sentence, some first written roughly then rewritten
snaps, t, built = [], timedelta(0), []
rough = {
    "The strongest reason is health.": "Cars are bad for health, I think this is the main thing.",
    "In conclusion, banning private cars": "So overall cars should be banned.",
}
save(snaps, t, "")
for p_i, para in enumerate(paragraphs):
    sentences = [s if s.endswith((".", "?")) else s for s in para.replace(". ", ".\n").split("\n")]
    current = []
    for s in sentences:
        key = next((k for k in rough if s.startswith(k)), None)
        if key:  # write a rough version first, later replace it
            current.append(rough[key])
            t += timedelta(seconds=rng.randint(60, 150))
            save(snaps, t, "\n\n".join(built + [" ".join(current)]))
            current[-1] = s
        else:
            current.append(s)
        t += timedelta(seconds=int(len(s) / rng.uniform(2.2, 3.5)) + rng.randint(20, 90))
        save(snaps, t, "\n\n".join(built + [" ".join(current)]))
    built.append(" ".join(current))
    if p_i == 1:  # an aside that gets written and then deleted
        aside = "Also cars are expensive to run and insurance keeps going up every year, especially for young drivers."
        t += timedelta(seconds=75)
        save(snaps, t, "\n\n".join(built[:-1] + [built[-1] + " " + aside]))
        t += timedelta(seconds=140)
        save(snaps, t, "\n\n".join(built))
    if p_i == 2:  # stop for the day, continue tomorrow
        t += timedelta(hours=19)
(HERE / "history_genuine.json").write_text(json.dumps(snaps, indent=1, ensure_ascii=False), encoding="utf-8")

# ---- pasted: title, then the whole essay at once, then one tiny fix
snaps = []
save(snaps, timedelta(0), "")
save(snaps, timedelta(seconds=40), paragraphs[0])
save(snaps, timedelta(minutes=3), essay.replace("most private cars", "most privat cars"))
save(snaps, timedelta(minutes=5), essay)
(HERE / "history_pasted.json").write_text(json.dumps(snaps, indent=1, ensure_ascii=False), encoding="utf-8")
print("ok")
