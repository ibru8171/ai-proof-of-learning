# ✍️ Proof of Learning

> Check the learning, not the text: evidence from the writing process plus a short viva about the student's own work, as a fair alternative to AI-text detectors.

[![tests](https://github.com/ibru8171/ai-proof-of-learning/actions/workflows/tests.yml/badge.svg)](https://github.com/ibru8171/ai-proof-of-learning/actions/workflows/tests.yml) ![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![Streamlit](https://img.shields.io/badge/UI-Streamlit-red) ![Claude](https://img.shields.io/badge/LLM-Claude-orange) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

![✍️ Proof of Learning screenshot](docs/screenshot.png)

## The problem it solves

Schools and universities everywhere are struggling with AI-written assignments. AI-text detectors
are unreliable: they flag honest students (especially non-native English writers) and miss edited
AI text. Teachers end up accusing the wrong people or giving up.

Proof of Learning changes the question from *"was this written by AI?"* (unanswerable) to *"did this
student do the learning?"* (answerable). It does that with two kinds of evidence:

1. **The writing process**: drafts saved while the student works show how the text grew.
2. **A short viva**: two or three questions about the student's *own* sentences, answered in their own words.

## Features

- **Writing editor that saves drafts automatically**, plus upload of an existing draft history (JSON).
- **Process analysis**:
  - drafts, writing sessions, active minutes, and words over time;
  - how much was revised (characters deleted or rewritten);
  - **bursts**: large blocks of text that appeared faster than anyone types;
  - a replay slider to watch the text grow draft by draft.
- **Viva generator**: questions that quote the student's own work and ask *why*, what a key term
  means, or how they'd answer a critic. These are hard to fake, easy for the real author.
- **Fair marking** of answers for understanding, not grammar or accent; reading the text back
  word for word scores zero.
- **Optional voice answers** transcribed on the device (faster-whisper).
- **Teacher report** (Markdown) with an overall evidence level, phrased for a supportive conversation.
  It never says "cheating". A strong viva overrides a thin draft history.

## How it works

```
 drafts ──► diff each pair ──► inserted / deleted / largest chunk / timing
                                   │
                  sessions, bursts, revision ratio, pace ──► process score (0-100) + signals
 final text ──► viva questions (Claude, or offline: argument sentences + key phrases)
 answers ──► marking (Claude, or offline: key-idea coverage, own words vs. recitation)
 process 40% + viva 60% ──► evidence level ──► teacher report
```

The viva counts most because explaining your own work in your own words is the strongest
evidence of learning. Process signals are framed as questions to ask ("where did this block come
from?"), since pasting from your own notes is legitimate.

## Quick start

```bash
git clone https://github.com/ibru8171/ai-proof-of-learning.git
cd ai-proof-of-learning
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. **It works without any API key**: the machine-learning
and rule-based parts run fully offline.

### Turn on the Claude features (optional)

With Claude enabled, viva questions are written by Claude for the specific argument, and answers are judged for understanding (kind, rationale for the teacher). Offline, rule-based questions and key-idea scoring are used.

Sign in once with the Anthropic CLI (`ant auth login`), **or** set an API key from
https://console.anthropic.com:

```bash
# macOS/Linux
export ANTHROPIC_API_KEY=sk-ant-...
# Windows PowerShell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
```

| Variable | Default | Purpose |
|---|---|---|
| `CLAUDE_MODEL` | `claude-opus-5-5` | Claude model to use |
| `CLAUDE_EFFORT` | `medium` | Reasoning effort: `low`, `medium`, `high`, `xhigh`, `max` |
| `AI_OFFLINE` | unset | Set to `1` to force offline mode |

If Claude declines a request, the API retries it automatically on a fallback model (server-side
fallback). If Claude is unreachable, the app falls back to its built-in logic, so it never breaks.

## Run the tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Project structure

```
prooflearn/
  process.py   draft-history analysis (diffs, bursts, sessions, revision, timeline)
  viva.py      viva questions and answer marking (Claude + offline)
  report.py    evidence level and teacher report
  speech.py    optional on-device voice answers
samples/       a sample essay and two draft histories (+ the script that builds them)
app.py         student and teacher views
tests/
```

## Draft history format

```json
[{"t": "2026-11-20T16:05:00", "text": ""},
 {"t": "2026-11-20T16:07:10", "text": "Should city centres ban private cars? ..."}]
```

`t` can be an ISO timestamp or seconds. Any editor that keeps version history can export to this
format; the built-in editor creates it for you.

## Fair use and limitations

- These are **signals to support professional judgement and a conversation**, never proof of
  misconduct on their own. Tell students in advance that drafts are saved and a short viva follows.
  Transparency is the point.
- A thin history is not suspicious by itself: some students write offline and paste in. The viva
  gives them a fair way to show their learning.
- Offline marking is keyword-based and can miss good answers phrased very differently. Use the
  Claude mode or the teacher's own reading for final decisions.
- Draft histories may contain student work: store them under your institution's data-protection rules.

## License

MIT. See [LICENSE](LICENSE).
