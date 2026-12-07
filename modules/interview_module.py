import re
import streamlit as st

from modules.ai_helper import ask_ai, text_to_speech, speech_to_text


def generate_questions(kind, role, resume):
    prompt = f"""
    Create exactly 5 interview questions for a student applying for {role}.

    Interview type: {kind}

    Resume context:
    {resume[:5000] if kind == "Resume-based" else "Not required"}

    Requirements:
    - Generate exactly 5 different questions.
    - Match the questions to the selected interview type.
    - Keep the difficulty suitable for a student or fresher.
    - Return only the questions, one question per line.
    - Do not include introductions or explanations.
    """

    response = ask_ai(prompt)

    questions = []

    for line in response.splitlines():
        line = line.strip()

        # Remove numbering and bullet points.
        line = re.sub(r"^\s*(?:\d+[\.\)]|[-*•])\s*", "", line)
        line = line.strip()

        if line:
            questions.append(line)

    questions = questions[:5]

    if len(questions) != 5:
        raise ValueError(
            f"AI generated only {len(questions)} valid questions. "
            "Please try again."
        )

    return questions


def reset_interview():
    keys = [
        "interview_questions",
        "interview_index",
        "interview_answers",
        "answer_ready",
        "last_feedback",
        "interview_config",
    ]

    for key in keys:
        st.session_state.pop(key, None)


def interview_page():

    st.header("🎙️ Voice AI Mock Interview")

    # Interview settings
    kind = st.selectbox(
        "Interview type",
        ["Technical", "HR / Behavioral", "Resume-based"]
    )

    role = st.text_input(
        "Target role",
        "AI/ML Intern"
    )

    resume = st.session_state.get("resume_text", "")

    # Resume validation
    if kind == "Resume-based" and not resume:
        st.warning(
            "Please upload your resume in the Resume Analyzer "
            "before starting a resume-based interview."
        )

    # Start / Reset interview
    if st.button("Start / Reset Interview"):

        if not role.strip():
            st.error("Please enter a target role.")
            return

        if kind == "Resume-based" and not resume:
            st.error("Upload your resume before starting.")
            return

        with st.spinner("Generating your interview questions..."):

            try:
                questions = generate_questions(
                    kind,
                    role,
                    resume
                )

                reset_interview()

                st.session_state.interview_questions = questions
                st.session_state.interview_index = 0
                st.session_state.interview_answers = []
                st.session_state.answer_ready = False

                st.session_state.interview_config = {
                    "kind": kind,
                    "role": role
                }

                st.rerun()

            except Exception as e:
                st.error(f"Question generation failed: {e}")

    # Retrieve interview data
    questions = st.session_state.get(
        "interview_questions", []
    )

    idx = st.session_state.get(
        "interview_index", 0
    )

    answers = st.session_state.get(
        "interview_answers", []
    )

    # No interview started
    if not questions:
        st.info("Click Start / Reset Interview to begin.")
        return

    # Detect changed settings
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

        st.write(f"Questions answered: {len(answers)}")

        if st.button("Generate Final Interview Report"):

            report_prompt = f"""
            Create a detailed mock interview performance report.

            Interview answers:
            {answers}

            Include:

            1. Overall performance summary.
            2. Strengths demonstrated.
            3. Mistakes and missing concepts.
            4. Communication and answer-structure suggestions.
            5. One improved sample answer for each question.
            6. Overall score out of 10.
            7. A short explanation of the scoring.

            Be fair, constructive and beginner-friendly.
            This is practice feedback, not a real hiring decision.
            """

            with st.spinner("Generating your final report..."):

                try:
                    report = ask_ai(report_prompt)
                    st.markdown(report)

                except Exception as e:
                    st.error(f"Report generation failed: {e}")

        if st.button("Start Another Interview"):
            reset_interview()
            st.rerun()

        return

    # Current question
    question = questions[idx]

    st.divider()

    st.subheader(
        f"Question {idx + 1} of {len(questions)}"
    )

    st.write(question)

    # Text-to-speech
    if st.button("🔊 Hear Question"):

        try:
            with st.spinner("Speaking question..."):
                text_to_speech(question)

        except Exception as e:
            st.error(f"Text-to-speech failed: {e}")

    # Voice recording
    recording = st.audio_input(
        "Record your answer",
        key=f"answer_audio_{idx}"
    )

    # Submit answer only once
    if not st.session_state.get("answer_ready", False):

        if st.button(
            "Submit Voice Answer",
            disabled=recording is None
        ):

            try:
                with st.spinner("Transcribing your answer..."):

                    transcript = speech_to_text(recording)

                if not transcript.strip():
                    st.warning(
                        "No speech was detected. Please record again."
                    )
                    return

                prompt = f"""
                Interview question:
                {question}

                Candidate answer:
                {transcript}

                Evaluate this answer.

                Include:
                1. Score out of 10.
                2. What was correct.
                3. Mistakes or missing information.
                4. How to improve the answer.
                5. A stronger sample answer.

                Be fair and constructive.
                Score the answer content, not accent or voice identity.
                """

                with st.spinner("Evaluating your answer..."):

                    feedback = ask_ai(prompt)

                # Save answer and feedback once
                st.session_state.interview_answers.append({
                    "question": question,
                    "answer": transcript,
                    "feedback": feedback
                })

                st.session_state.answer_ready = True
                st.session_state.last_transcript = transcript
                st.session_state.last_feedback = feedback

                st.rerun()

            except Exception as e:
                st.error(f"Answer processing failed: {e}")

    # Display feedback after submission
    if st.session_state.get("answer_ready", False):

        st.divider()

        st.markdown("### Your Answer")

        st.write(
            st.session_state.get("last_transcript", "")
        )

        st.markdown("### AI Feedback")

        st.markdown(
            st.session_state.get("last_feedback", "")
        )

        if st.button("Next Question"):

            st.session_state.interview_index += 1
            st.session_state.answer_ready = False

            st.session_state.pop("last_feedback", None)
            st.session_state.pop("last_transcript", None)

            st.rerun()

    # Skip question
    if not st.session_state.get("answer_ready", False):

        if st.button("Skip Question"):

            st.session_state.interview_index += 1
            st.rerun()