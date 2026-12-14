"""Proof of Learning: show *how* work was made and talk about it, instead of guessing with AI detectors."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

from prooflearn import analyze, combine, load_history, make_questions, score_answers, teacher_report
from prooflearn.llm import llm_available
from prooflearn.speech import can_listen, transcribe

ROOT = Path(__file__).resolve().parent
SAMPLES = {"Sample: written step by step": ROOT / "samples" / "history_genuine.json",
           "Sample: pasted in almost at once": ROOT / "samples" / "history_pasted.json"}

st.set_page_config(page_title="Proof of Learning", page_icon="✍️", layout="wide")
st.title("✍️ Proof of Learning")
st.caption("Evidence of learning from the writing process and a short conversation about the work, "
           "instead of unreliable AI-text detectors.")

ss = st.session_state
ss.setdefault("snapshots", [])
ss.setdefault("questions", [])
ss.setdefault("answers", [])
ss.setdefault("scores", None)
if "pending_text" in ss:  # widget values can only be set before the widget is drawn
    ss["editor"] = ss.pop("pending_text")


def snapshot() -> None:
    text = ss.get("editor", "")
    if not ss["snapshots"] or ss["snapshots"][-1]["text"] != text:
        ss["snapshots"].append({"t": datetime.now(timezone.utc).isoformat(timespec="seconds"), "text": text})


def reset_viva() -> None:
    ss.update(questions=[], answers=[], scores=None)


with st.sidebar:
    student = st.text_input("Student", "Student A")
    title = st.text_input("Assignment", "Should city centres ban private cars?")
    st.write("Viva questions and marking: " + ("✅ Claude" if llm_available() else "⚪ offline rules"))
    st.divider()
    sample = st.selectbox("Load a sample instead", ["-", *SAMPLES])
    if st.button("Load sample") and sample in SAMPLES:
        ss["snapshots"] = json.loads(SAMPLES[sample].read_text(encoding="utf-8"))
        ss["pending_text"] = ss["snapshots"][-1]["text"]
        reset_viva()
        st.rerun()
    if st.button("Start over"):
        ss.update(snapshots=[], pending_text="")
        reset_viva()
        st.rerun()

tab_write, tab_viva, tab_teacher = st.tabs(["1 · Write", "2 · Viva", "3 · Teacher view"])

with tab_write:
    st.write("Write here. A draft is saved every time you click outside the box or press **Save draft**. "
             "The saved history is how you show your process, so there is nothing to fear from it.")
    st.text_area("Your work", key="editor", height=360, on_change=snapshot)
    c1, c2, c3 = st.columns(3)
    c1.button("Save draft", on_click=snapshot)
    c2.download_button("Download my draft history", json.dumps(ss["snapshots"], ensure_ascii=False, indent=1),
                       "draft_history.json", "application/json", disabled=not ss["snapshots"])
    uploaded = c3.file_uploader("Or upload a draft history (JSON)", type="json", label_visibility="collapsed")
    if uploaded is not None and st.button("Use uploaded history"):
        try:
            data = json.loads(uploaded.getvalue())
            load_history(data)  # validates
            ss["snapshots"] = data if isinstance(data, list) else data.get("snapshots", [])
            ss["pending_text"] = ss["snapshots"][-1]["text"]
            reset_viva()
            st.rerun()
        except Exception as exc:
            st.error(f"That file is not a draft history: {exc}")
    n_drafts = len(ss["snapshots"])
    st.caption(f"{n_drafts} draft{'' if n_drafts == 1 else 's'} saved · {len(ss.get('editor', '').split())} words")

final_text = ss["snapshots"][-1]["text"] if ss["snapshots"] else ss.get("editor", "")

with tab_viva:
    if len(final_text.split()) < 60:
        st.info("Write (or load) at least 60 words first.")
    else:
        if not ss["questions"]:
            st.write("Three short questions about **your own work**. Answer in your own words, as if talking "
                     "to your teacher. There are no trick questions.")
            if st.button("Start the viva", type="primary"):
                with st.spinner("Reading your work..."):
                    qs, source = make_questions(final_text, 3)
                ss.update(questions=qs, answers=[""] * len(qs), scores=None, q_source=source)
                st.rerun()
        else:
            for i, q in enumerate(ss["questions"]):
                st.markdown(f"**Q{i + 1}. {q.question}**")
                if can_listen():
                    audio = st.audio_input("Answer by voice", key=f"audio{i}")
                    if audio is not None and not ss["answers"][i]:
                        ss["answers"][i] = transcribe(audio.getvalue()) or ""
                ss["answers"][i] = st.text_area("Your answer", ss["answers"][i], key=f"ans{i}", height=100,
                                                label_visibility="collapsed")
            if st.button("Finish the viva", type="primary", disabled=not all(a.strip() for a in ss["answers"])):
                with st.spinner("Marking..."):
                    scores, source = score_answers(final_text, ss["questions"], ss["answers"])
                ss.update(scores=scores, s_source=source)
                st.success("Thank you. Your teacher will see your answers alongside your work.")
            st.caption(f"Questions written by: {ss.get('q_source', '-')}")

with tab_teacher:
    if not ss["snapshots"]:
        st.info("No draft history yet. Ask the student to write in step 1, or load a sample from the sidebar.")
    else:
        report = analyze(load_history(ss["snapshots"]))
        evidence = combine(report, ss["scores"])
        st.subheader(evidence.level)
        st.write(evidence.summary)
        m = st.columns(5)
        m[0].metric("Process evidence", f"{report.score}/100")
        m[1].metric("Viva", f"{evidence.viva_score}/100" if evidence.viva_score is not None else "not taken")
        m[2].metric("Drafts", report.snapshots)
        m[3].metric("Sessions", report.sessions)
        m[4].metric("Revision ratio", report.revision_ratio)

        left, right = st.columns([3, 2])
        with left:
            st.markdown("**Words over time**")
            tl = pd.DataFrame(report.timeline, columns=["minute", "words"]).set_index("minute")
            st.line_chart(tl)
        with right:
            for p in report.positives:
                st.markdown(f"✅ {p}")
            for c in report.concerns:
                st.markdown(f"⚠️ {c}")
            for b in report.bursts:
                st.caption(f"Minute {b.at_min}: {b.chars} characters appeared at once: “{b.preview}…”")

        st.markdown("**Replay the writing**")
        n = len(ss["snapshots"])
        k = st.slider("Draft", 1, n, n) if n > 1 else 1
        st.text_area("Text at this draft", ss["snapshots"][k - 1]["text"], height=180, disabled=True, key=f"replay{k}")

        if ss["questions"]:
            st.markdown("**Viva**")
            for i, q in enumerate(ss["questions"]):
                s = ss["scores"][i] if ss["scores"] else None
                st.markdown(f"Q{i + 1}. {q.question}  \n> {ss['answers'][i] or '(no answer yet)'}"
                            + (f"  \n**{s.score}/2**: {s.rationale}" if s else ""))
        md = teacher_report(student, title, report, ss["questions"], ss["answers"], ss["scores"], evidence)
        st.download_button("Download report (Markdown)", md, "proof_of_learning_report.md")
        st.caption("Signals support a conversation with the student. They are never proof of misconduct on their own.")
