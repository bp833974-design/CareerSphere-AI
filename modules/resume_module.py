import streamlit as st
import re
from pypdf import PdfReader
from modules.ai_helper import ask_ai


def extract_pdf_text(uploaded_file):
    reader = PdfReader(uploaded_file)
    return "\n".join(
        page.extract_text() or "" for page in reader.pages
    )


def calculate_ats_score(text, job_description=""):

    score = 0
    text_lower = text.lower()

    # 1. Resume section analysis
    sections = [
        "education",
        "experience",
        "skills",
        "projects",
        "certifications"
    ]

    found_sections = [
        section for section in sections
        if section in text_lower
    ]

    section_score = (len(found_sections) / len(sections)) * 40
    score += section_score

    # 2. Contact information
    contact_score = 0

    if re.search(r'\S+@\S+\.\S+', text):
        contact_score += 10

    if re.search(r'\b\d{10}\b', text):
        contact_score += 10

    score += contact_score

    # 3. Quantifiable achievements
    numbers = re.findall(r'\b\d+%?\b', text)

    achievement_score = min(len(numbers) * 3, 15)
    score += achievement_score

    # 4. Job description keyword matching
    missing_keywords = []
    matched_keywords = []

    if job_description.strip():

        stopwords = {
            "and", "the", "for", "with", "from",
            "this", "that", "you", "your", "are",
            "will", "have", "has", "our", "their",
            "a", "an", "to", "in", "of", "on",
            "is", "as", "or", "be", "by"
        }

        keywords = set(
            re.findall(r'\b[a-zA-Z][a-zA-Z+#.]{1,}\b',
                       job_description.lower())
        )

        keywords = keywords - stopwords

        for keyword in keywords:
            if keyword in text_lower:
                matched_keywords.append(keyword)
            else:
                missing_keywords.append(keyword)

        if keywords:
            keyword_score = (
                len(matched_keywords) / len(keywords)
            ) * 25
        else:
            keyword_score = 0

        score += keyword_score

    else:
        score += 10

    return (
        round(min(score, 100)),
        found_sections,
        matched_keywords,
        missing_keywords
    )


def resume_page():

    st.header("📄 AI Resume Intelligence Analyzer")

    st.write(
        "Analyze your resume, estimate ATS compatibility "
        "and identify areas for improvement."
    )

    file = st.file_uploader(
        "Upload your resume (PDF)",
        type=["pdf"],
        key="resume_upload"
    )

    job_description = st.text_area(
        "Paste Job Description (Optional)",
        placeholder="Paste the job description here to check keyword matching..."
    )

    if file and st.button("Analyze Resume"):

        try:

            text = extract_pdf_text(file)

            if not text.strip():
                st.error(
                    "No readable text found. "
                    "Try uploading a text-based PDF."
                )
                return

            st.session_state["resume_text"] = text

            # ATS analysis
            ats_score, sections, matched, missing = (
                calculate_ats_score(text, job_description)
            )

            st.subheader("📊 ATS Compatibility Analysis")

            st.metric("Estimated ATS Score", f"{ats_score}/100")

            st.progress(ats_score / 100)

            st.caption(
                "This is an approximate screening indicator, "
                "not a score from an actual employer ATS."
            )

            # Resume sections
            st.subheader("📑 Resume Section Analysis")

            st.write("**Sections detected:**")

            if sections:
                st.write(", ".join(sections))
            else:
                st.warning("No standard resume sections detected.")

            # Keyword matching
            if job_description.strip():

                st.subheader("🔍 Job Description Matching")

                st.success(
                    f"Matched keywords: {len(matched)}"
                )

                st.write("**Matched keywords:**")

                st.write(", ".join(matched) if matched else "None found")

                st.write("**Missing keywords:**")

                st.write(", ".join(missing) if missing else "None found")

            # AI analysis
            prompt = f"""
You are an expert resume reviewer and career coach.

Analyze the following resume.

Provide these sections:

1. Professional Profile Summary
2. Technical Skills Found
3. Soft Skills Found
4. Resume Strengths
5. Missing or Weak Resume Sections
6. ATS Improvement Suggestions
7. Suggestions to improve project descriptions
8. Suggested Entry-Level Job Roles

If a job description is provided, also include:

9. Job Description Compatibility
10. Relevant Missing Skills
11. Specific Resume Improvement Suggestions

IMPORTANT:
- Do not invent experience or qualifications.
- Do not claim that the candidate has skills not present.
- Give practical and beginner-friendly suggestions.
- Be supportive and specific.

RESUME:
{text[:12000]}

JOB DESCRIPTION:
{job_description[:5000]}
"""

            with st.spinner("AI is analyzing your resume..."):

                result = ask_ai(prompt)

            st.subheader("🤖 AI Resume Analysis")

            st.markdown(result)

            st.success("Resume analysis completed!")

        except Exception as e:

            st.error(f"Could not analyze resume: {e}")