import streamlit as st
from modules.ai_helper import ask_ai, text_to_speech, speech_to_text

def interview_page():
    st.header("🎙️ Voice AI Mock Interview")

    kind = st.selectbox(
        "Interview type",
        ["Technical", "HR / Behavioral", "Resume-based"]
    )

    role = st.text_input("Target role", "AI/ML Intern")
    resume = st.session_state.get("resume_text", "")

    if kind == "Resume-based" and not resume:
        st.warning("Upload your resume first, or choose Technical / HR.")

    if "interview_questions" not in st.session_state or st.button("Start / Reset Interview"):
        prompt = f"""Create exactly 5 interview questions for a student applying for {role}.
Interview type: {kind}. Use resume context if available: {resume[:5000]}.
Return only one question per line, without numbering."""

        try:
            questions = ask_ai(prompt).strip().splitlines()

            st.session_state.interview_questions = [
                q.strip("- ").strip() for q in questions if q.strip()
            ][:5]

            st.session_state.interview_index = 0
            st.session_state.interview_answers = []
            st.session_state["answer_ready"] = False

        except Exception as e:
            st.error(f"Question generation failed: {e}")
            return

    questions = st.session_state.get("interview_questions", [])
    idx = st.session_state.get("interview_index", 0)

    if not questions:
        st.info("Click Start / Reset Interview.")
        return

    if idx >= len(questions):
        st.success("Interview completed!")

        if st.button("Generate final report"):
            answers = st.session_state.get("interview_answers", [])

            report_prompt = f"""Create a mock interview report. For each question and answer,
identify strengths, mistakes, missing points and one improved answer.
Give an overall score out of 10 with a short rubric explanation.
This is coaching, not a real hiring decision.
Interview data: {answers}"""

            try:
                st.markdown(ask_ai(report_prompt))
            except Exception as e:
                st.error(str(e))

        return

    question = questions[idx]

    st.subheader(f"Question {idx + 1} of {len(questions)}")
    st.write(question)


    if st.button("🔊 Hear question"):
        try:
            text_to_speech(question)
        except Exception as e:
            st.error(f"TTS failed: {e}")

    recording = st.audio_input("Record your answer")

    if recording and st.button("Submit voice answer"):
        try:
            with st.spinner("Transcribing your answer..."):
                transcript = speech_to_text(recording)

            st.write("**Transcript:**", transcript)

            prompt = f"""Evaluate this interview answer to the question: {question}
Candidate answer: {transcript}
Give score out of 10, what was correct, mistakes/missing details,
how to improve, and a sample stronger answer. Be fair and constructive.
Score answer content, not accent or voice identity."""

            with st.spinner("Evaluating answer..."):
                feedback = ask_ai(prompt)

            st.markdown(feedback)

            st.session_state.interview_answers.append({
                "question": question,
                "answer": transcript,
                "feedback": feedback
            })

            st.session_state["answer_ready"] = True
            st.session_state["last_feedback"] = feedback

        except Exception as e:
            st.error(f"Answer processing failed: {e}")

    if st.session_state.get("answer_ready"):
        st.markdown(st.session_state.get("last_feedback", ""))

        if st.button("Next question"):
            st.session_state.interview_index += 1
            st.session_state["answer_ready"] = False
            st.session_state.pop("last_feedback", None)
            st.rerun()

    if st.button("Skip question"):
        st.session_state.interview_index += 1
        st.session_state["answer_ready"] = False
        st.session_state.pop("last_feedback", None)
        st.rerun()
