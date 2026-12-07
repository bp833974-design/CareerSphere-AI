
import streamlit as st
from modules.ai_helper import ask_ai, text_to_speech, speech_to_text


def interview_page():

    # Page styling
    st.markdown("""
    <style>
    .interview-hero {
        background: linear-gradient(120deg, #312e81, #6d28d9, #4338ca);
        padding: 25px;
        border-radius: 16px;
        margin-bottom: 22px;
        border: 1px solid #7665d8;
    }
    .interview-hero h2 {
        color: white !important;
        margin: 0 0 8px 0;
    }
    .interview-hero p {
        color: #e0e7ff;
        margin: 0;
    }
    .question-box {
        background: #17243b;
        border: 1px solid #6553b8;
        border-radius: 14px;
        padding: 22px;
        margin: 12px 0 20px 0;
    }
    .question-label {
        color: #c4b5fd;
        font-size: 13px;
        font-weight: 600;
        margin-bottom: 10px;
    }
    .question-text {
        color: #f8fafc;
        font-size: 19px;
        line-height: 1.6;
    }
    </style>
    """, unsafe_allow_html=True)

    # Header
    st.markdown("""
    <div class="interview-hero">
        <h2>🎙️ AI Mock Interview</h2>
        <p>Practice confidently. Improve continuously. Get interview-ready.</p>
    </div>
    """, unsafe_allow_html=True)

    # Interview configuration
    st.markdown("### ⚙️ Interview Setup")

    col1, col2 = st.columns(2)

    with col1:
        kind = st.selectbox(
            "Interview type",
            ["Technical", "HR / Behavioral", "Resume-based"]
        )

    with col2:
        role = st.text_input("Target role", "AI/ML Intern")

    resume = st.session_state.get("resume_text", "")

    if kind == "Resume-based" and not resume:
        st.warning("Upload your resume first, or choose Technical / HR.")


    if "interview_questions" not in st.session_state or st.button(
        "🔄 Start / Reset Interview",
        use_container_width=True
    ):
        if kind == "Technical":

            prompt = f"""
You are an expert technical interviewer.

Create exactly 5 unique technical interview questions
for a student applying for the role of {role}.

Focus on technical concepts relevant to this role,
including programming, tools, technologies,
fundamentals and practical problem-solving.

Rules:
- Ask only technical questions.
- Do not use resume information.
- Do not mention specific resume projects.
- Do not ask HR or behavioural questions.
- Make questions suitable for a student or intern.
- Return exactly 5 questions.
- Return one question per line without numbering.
"""

        elif kind == "HR / Behavioral":

            prompt = f"""
You are an expert HR interviewer.

Create exactly 5 unique HR / Behavioral interview questions
for a student applying for the role of {role}.

Cover topics such as:
- Self-introduction
- Strengths and weaknesses
- Teamwork and collaboration
- Leadership and conflict handling
- Problem-solving and career goals

Rules:
- Ask only HR / behavioural questions.
- Do not use resume information.
- Do not mention specific resume projects.
- Do not ask technical knowledge questions.
- Make questions suitable for a student or intern.
- Return exactly 5 questions.
- Return one question per line without numbering.
"""

        else:

            if not resume.strip():
                st.warning(
                    "Upload and analyze your resume first "
                    "before starting a Resume-based interview."
                )
                st.stop()

            prompt = f"""
You are an expert resume-based technical interviewer.

Create exactly 5 unique interview questions
for a student applying for the role of {role}.

Use the following resume as the ONLY source
for candidate-specific questions:

RESUME:
{resume[:5000]}

Ask about actual projects, skills, education,
certifications and experience mentioned in the resume.

Rules:
- Questions must be based on the uploaded resume.
- Do not invent projects, skills or achievements.
- Ask about different areas of the resume.
- Return exactly 5 questions.
- Return one question per line without numbering.
"""

        try:
            with st.spinner("Preparing your interview questions..."):
                questions = ask_ai(prompt).strip().splitlines()

            cleaned_questions = [
                q.strip().lstrip("0123456789.-) ").strip()
                for q in questions
                if q.strip()
            ]

            if len(cleaned_questions) < 5:
                st.error(
                    "The AI generated fewer than 5 questions. "
                    "Please restart the interview."
                )
                return

            st.session_state.interview_questions = cleaned_questions[:5]

            st.session_state.interview_index = 0
            st.session_state.interview_answers = []
            st.session_state["answer_ready"] = False
            st.session_state.pop("last_feedback", None)
            st.session_state.pop("last_followup", None)
            st.session_state["interview_config"] = {
                "kind": kind,
                "role": role
            }

        except Exception as e:
            st.error(f"Question generation failed: {e}")
            return


    questions = st.session_state.get("interview_questions", [])
    idx = st.session_state.get("interview_index", 0)

    if not questions:
        st.info("Start an interview to generate your questions.")
        return
        config = st.session_state.get("interview_config", {})

    if config.get("kind") != kind or config.get("role") != role:
        st.warning(
            "Your interview settings have changed. "
            "Click Start / Reset Interview to generate new questions."
        )
        return

    # Interview completed
    if idx >= len(questions):
        st.success("🎉 Interview completed!")

        st.progress(1.0, text="All questions completed")

        st.markdown("### 📊 Your Interview Summary")

        answers = st.session_state.get("interview_answers", [])
        st.metric("Questions answered", len(answers))

        if st.button("📄 Generate Final Report", use_container_width=True):
            report_prompt = f"""Create a professional Mock Interview Report – Coaching Edition.

Analyze the following submitted interview answers.

Interview data: {answers}

For EACH submitted answer, include:

### Question [number]: [Question]

**Your Answer:**
[Candidate's answer]

**Strengths:**
- List the correct points.

**Mistakes / Missing Points:**
- List important mistakes or missing concepts.

**Improved Answer:**
Provide a complete, interview-ready answer.

After all questions, include:

## Overall Performance
- Overall score out of 10.
- Short explanation of the score.
- Key strengths.
- Main areas for improvement.

## Next Steps for Improvement
Give 5 practical suggestions.

Important formatting rules:
- Use Markdown headings and bullet points.
- Do NOT use tables.
- Do NOT use HTML tags such as <br>, <p>, or <div>.
- Do NOT include unanswered or skipped questions.
- Evaluate only the answers actually submitted.
- Keep feedback constructive and professional.
- Do not invent answers or achievements.
- This is coaching, not a real hiring decision."""

            try:
                with st.spinner("Generating your interview report..."):
                    report = ask_ai(report_prompt)

                st.markdown("### 📝 Your Performance Report")
                st.markdown(report)

            except Exception as e:
                st.error(str(e))

        return

    # Progress
    st.markdown("### 📍 Interview Progress")

    progress = idx / len(questions)
    st.progress(
        progress,
        text=f"Question {idx + 1} of {len(questions)}"
    )

    # Current question
    question = questions[idx]

    st.markdown(f"""
    <div class="question-box">
        <div class="question-label">QUESTION {idx + 1}</div>
        <div class="question-text">{question}</div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🔊 Hear Question"):
        try:
            st.audio(text_to_speech(question), format="audio/wav")
        except Exception as e:
            st.error(f"TTS failed: {e}")

    # Recording section
    st.markdown("### 🎤 Record Your Answer")
    st.caption("Speak clearly and explain your answer in your own words.")

    recording = st.audio_input(
        "Record your answer",
        key=f"audio_input_{kind}_{role}_{st.session_state.interview_index}"
    )

    if recording:
        st.download_button(
            label="⬇️ Download Recorded Audio",
            data=recording.getvalue(),
            file_name="interview_answer.wav",
            mime="audio/wav"
        )

        st.caption(f"Audio received: {recording.size} bytes")

    # Submit answer
    if recording and st.button(
        "✨ Submit Answer for AI Evaluation",
        use_container_width=True
    ):
        try:
            with st.spinner("Transcribing your answer..."):
                transcript = speech_to_text(recording)

            st.markdown("#### 🗣️ Your Transcript")
            st.info(transcript)

            prompt = f"""Evaluate this interview answer fairly.

Question: {question}
Candidate answer: {transcript}

Evaluate the answer based on correctness, relevance, and completeness
according to what the question actually asks.

Rules:
- Do not expect equations, examples, or implementation details unless the question asks for them.
- Do not penalize minor grammar or speech-to-text errors if the meaning is clear.
- Do not invent mistakes or demand unnecessary advanced details.
- Give a realistic score based on the answer's actual quality.

Use exactly this format:

**Score: X/10**

**What was correct:**
- Give up to 3 short points.

**What can be improved:**
- Give up to 3 important points.

**Sample stronger answer:**
- Provide one complete, interview-ready answer of approximately 80–120 words.

Keep the feedback concise, constructive, and specific.
Evaluate answer content, not accent or voice identity."""

            with st.spinner("Evaluating your answer..."):
                feedback = ask_ai(prompt)

            followup_prompt = f"""You are an adaptive AI interviewer.

Original question: {question}
Candidate's answer: {transcript}

Based on the answer, generate ONE relevant follow-up interview question.
- Explore a concept that needs clarification or deeper understanding.
- If the answer is already complete, ask a challenging related question.
- Do not repeat the original question.
- Return only the question."""

            with st.spinner("Generating an adaptive follow-up..."):
                followup_question = ask_ai(followup_prompt)

            st.session_state.interview_answers.append({
                "question": question,
                "answer": transcript,
                "feedback": feedback,
                "followup_question": followup_question
            })

            st.session_state["answer_ready"] = True
            st.session_state["last_feedback"] = feedback
            st.session_state["last_followup"] = followup_question

            st.rerun()

        except Exception as e:
            st.error(f"Answer processing failed: {e}")

    # Feedback and follow-up
    if st.session_state.get("answer_ready"):

        st.markdown("---")
        st.markdown("### 📊 AI Evaluation")

        with st.container(border=True):
            st.markdown(st.session_state.get("last_feedback", ""))

        st.markdown("### 🧠 Adaptive Follow-up")

        with st.container(border=True):
            st.write(
                st.session_state.get("last_followup", "")
            )

        if st.button("➡️ Next Question", use_container_width=True):
            st.session_state.pop("last_followup", None)
            st.session_state.interview_index += 1
            st.session_state["answer_ready"] = False
            st.session_state.pop("last_feedback", None)
            st.rerun()

    # Skip question
    if not st.session_state.get("answer_ready"):
        if st.button("⏭️ Skip This Question"):
            st.session_state.interview_index += 1
            st.session_state["answer_ready"] = False
            st.rerun()
