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


        # Extract meaningful job-related keywords
        stopwords.update({
            "we", "good", "candidate", "should", "preferred",
            "welcome", "looking", "freshers", "knowledge",
            "basic", "experience", "skills", "skill",
            "ability", "strong", "excellent", "required",
            "requirements", "responsibilities", "role",
            "job", "work", "working", "team", "including",
            "must", "will", "would", "you", "your",
            "our", "the", "and", "for", "with", "from",
            "this", "that", "are", "is", "to", "of",
            "in", "on", "an", "a", "as", "be"
        })

        keywords = set(
            re.findall(
                r'\b[a-zA-Z][a-zA-Z+#.]{1,}\b',
                job_description.lower()
            )
        )

        keywords = keywords - stopwords

        for keyword in sorted(keywords):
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
You are an expert ATS resume reviewer and career coach.

Analyze the resume carefully and generate a COMPLETE, detailed,
well-structured report.

Provide ALL the following sections. Do not skip any section.

1. Professional Profile Summary
- Write a concise, professional summary based only on the resume.
- Mention education, actual skills, projects and career interests.

2. Technical Skills Found
- Group skills into Programming, Data Science, AI/ML, Tools and Technologies.
- Include only skills actually mentioned in the resume.

3. Soft Skills Found
- Identify soft skills supported by evidence in the resume.
- Briefly explain the evidence for each skill.

4. Resume Strengths
- Give at least 4 specific strengths.

5. Missing or Weak Resume Sections
- Identify missing, incomplete or weak sections.
- Explain why each section needs improvement.
- Suggest practical improvements.

6. ATS Improvement Suggestions
- Give at least 5 actionable suggestions.
- Focus on formatting, headings, readability and relevant keywords.

7. Suggestions to Improve Project Descriptions
- Explain how to improve project descriptions.
- Provide before-and-after examples when project details are available.
- Never invent project outcomes, accuracy scores, percentages,
  achievements or performance metrics.
- If actual metrics are unavailable, suggest what the candidate
  could measure instead.

8. Suggested Entry-Level Job Roles
- Suggest at least 5 realistic entry-level roles suitable for
  the candidate's actual education, skills and projects.
- For EACH role, provide:
  a. Job role name
  b. Why the candidate is suitable
  c. Typical responsibilities
  d. Important skills to learn next

JOB DESCRIPTION ANALYSIS:

If a job description is provided, also include:

9. Job Description Compatibility
- Explain how closely the resume matches the job requirements.
- Highlight relevant experience, projects and skills.

10. Relevant Missing Skills
- List only important technical skills, tools, technologies
  and role-specific competencies required by the job description
  but not found in the resume.
- Ignore generic words such as "good", "we", "should",
  "candidate", "looking", "welcome" and "experience".
- Do not classify ordinary English words as missing skills.

11. Specific Resume Improvement Suggestions
- Recommend specific changes to improve alignment with the
  provided job description.
- Never suggest falsely claiming skills or experience.

IMPORTANT RULES:
- Complete all sections from 1 to 11 when a job description is provided.
- Never leave a section empty.
- Use ONLY facts explicitly present in the uploaded resume.
- Never invent or assume the candidate's name, college,
  CGPA, education, contact details, experience or achievements.
- Never invent project datasets, record counts, accuracy,
  percentages, rankings or performance results.
- Never create fictional before-and-after project examples.
- If actual project details are insufficient, provide
  a general improvement template instead.
- Never recommend claiming a skill the candidate does not have.
- Clearly label missing skills as skills to learn, not existing skills.
- Suggestions involving training, deployment or certifications
  must be labelled as future learning suggestions unless
  supported by the resume.
- If information is unavailable, write "Not specified in resume."
- Keep all recommendations realistic for a student or fresher.
- Use simple, professional and beginner-friendly language.

STRICT FACTUAL ACCURACY:
Every statement about the candidate must be traceable to the uploaded resume.

Never convert an example into a claimed achievement.
Never insert hypothetical numbers into the improved project descriptions.
Never create sample names, phone numbers, email addresses,
college names, URLs, dataset sizes or performance metrics.

When rewriting project descriptions:
- Preserve the original facts.
- Improve wording without changing the actual work.
- Use placeholders such as [dataset size] only when necessary.
- Label hypothetical examples clearly as suggestions.

Never assume that a model was trained, deployed or optimized
unless the resume explicitly confirms it.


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
