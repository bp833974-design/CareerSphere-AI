import streamlit as st
from pypdf import PdfReader
from modules.ai_helper import ask_ai
from urllib.parse import quote_plus
import re


def extract_pdf_text(file):
    reader = PdfReader(file)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def calculate_match_score(resume, job_description):

    skill_categories = {
        "Python": ["python"],
        "Java": ["java"],
        "C Programming": ["c programming", " c "],
        "SQL": ["sql", "mysql", "postgresql"],
        "Excel": ["excel", "microsoft excel"],
        "Power BI": ["power bi"],
        "Tableau": ["tableau"],
        "Machine Learning": ["machine learning", "ml"],
        "Deep Learning": ["deep learning"],
        "Statistics": ["statistics", "statistical analysis"],
        "Data Analysis": ["data analysis", "data analytics"],
        "Data Cleaning": ["data cleaning", "data preprocessing"],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "DBMS": ["dbms", "database management"],
        "Communication": ["communication skills"],
        "Problem Solving": ["problem solving"],
        "EDA": ["exploratory data analysis", "eda"],
        "Artificial Intelligence": ["artificial intelligence"]
    }

    resume_lower = " " + resume.lower() + " "
    job_lower = " " + job_description.lower() + " "

    required_skills = []
    matched_skills = []
    missing_skills = []

    for skill, keywords in skill_categories.items():

        job_has_skill = any(
            keyword in job_lower for keyword in keywords
        )

        resume_has_skill = any(
            keyword in resume_lower for keyword in keywords
        )

        if job_has_skill:
            required_skills.append(skill)

            if resume_has_skill:
                matched_skills.append(skill)
            else:
                missing_skills.append(skill)

    if not required_skills:
        return 0, [], []

    score = round(
        (len(matched_skills) / len(required_skills)) * 100
    )

    return score, matched_skills, missing_skills

def opportunity_page():

    st.header("🎓 Opportunity Navigator")

    st.write(
        "Discover opportunities, check eligibility "
        "and match your resume with job requirements."
    )

    # PART 1: STUDENT PROFILE

    st.subheader("👤 Student Profile")

    degree = st.text_input("Degree", "BE")
    branch = st.text_input(
        "Branch",
        "Artificial Intelligence and Data Science"
    )

    year = st.selectbox(
        "Academic Year",
        ["1st Year", "2nd Year", "3rd Year", "4th Year", "Graduate"]
    )

    skills = st.text_input(
        "Your Skills",
        placeholder="Python, SQL, Excel, Machine Learning"
    )

    role = st.text_input(
        "Preferred Role",
        placeholder="Data Analyst Intern"
    )

    # PART 2: JOB SEARCH

    st.divider()
    st.subheader("🔍 Find Internships and Jobs")

    if st.button("Find Opportunities"):

        if not role.strip():
            st.warning("Enter your preferred role.")
        else:

            search_query = quote_plus(
                f"{role} internship {branch} {skills} India"
            )

            st.success("Your opportunity searches are ready!")

            st.markdown(
                "[Search Internships on Internshala]"
                "(https://internshala.com/internships/)"
            )

            st.markdown(
                f"[Search Jobs on LinkedIn]"
                f"(https://www.linkedin.com/jobs/search/?keywords={search_query})"
            )

            st.markdown(
                f"[Search Jobs on Naukri]"
                f"(https://www.naukri.com/{quote_plus(role)}-jobs)"
            )

            st.markdown(
                f"[Search Jobs on Google]"
                f"(https://www.google.com/search?q={search_query}+jobs)"
            )

    # PART 3: AI JOB MATCHING

    st.divider()
    st.subheader("🤖 AI Resume–Job Matching")

    resume_file = st.file_uploader(
        "Upload your resume (PDF)",
        type=["pdf"],
        key="matching_resume"
    )

    job_description = st.text_area(
        "Paste the internship or job description",
        height=200,
        placeholder="Paste the complete job description here..."
    )

    if st.button("Analyze Job Match"):

        if not resume_file:
            st.warning("Please upload your resume.")
        elif not job_description.strip():
            st.warning("Please paste a job description.")
        else:

            try:
                resume_text = extract_pdf_text(resume_file)

                if not resume_text.strip():
                    st.error("No readable text found in your resume.")
                    return

                score, matched, missing = calculate_match_score(
                    resume_text,
                    job_description
                )

                st.subheader("📊 Resume Match Results")

                st.metric("Estimated Keyword Match", f"{score}%")
                st.progress(score / 100)

                st.caption(
                    "This is a simple keyword-overlap estimate, "
                    "not a professional ATS or hiring score."
                )

                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("### ✅ Matching Keywords")
                    st.write(", ".join(matched) if matched else "No matches found.")

                with col2:
                    st.markdown("### 📌 Missing Keywords")
                    st.write(", ".join(missing) if missing else "No missing keywords found.")

                prompt = f"""
                You are an AI career advisor.

                Compare the candidate's resume with the job description.

                Provide:
                1. Candidate profile summary.
                2. Relevant skills.
                3. Matching job requirements.
                4. Missing or weak skills.
                5. Resume improvement suggestions.
                6. Skills the candidate should learn.
                7. Overall suitability for this opportunity.

                Do not invent qualifications or experience.
                Be supportive and realistic.

                RESUME:
                {resume_text[:10000]}

                JOB DESCRIPTION:
                {job_description[:8000]}
                """

                with st.spinner("AI is analyzing your job match..."):
                    result = ask_ai(prompt)

                st.subheader("🧠 AI Career Recommendations")
                st.markdown(result)

            except Exception as e:
                st.error(f"Job matching failed: {e}")

    # PART 4: PDF ELIGIBILITY CHECKER

    st.divider()
    st.subheader("📄 Check Opportunity Eligibility")

    st.write("Upload an official internship or scholarship notice.")

    notice_file = st.file_uploader(
        "Upload opportunity notice (PDF)",
        type=["pdf"],
        key="opp_pdf"
    )

    profile = st.text_area(
        "Student profile",
        value=f"""
Degree: {degree}
Branch: {branch}
Academic Year: {year}
Skills: {skills}
Preferred Role: {role}
""",
        key="eligibility_profile"
    )

    if notice_file and st.button("Check Opportunity"):

        try:
            notice = extract_pdf_text(notice_file)

            if not notice.strip():
                st.error("No readable text found in this PDF.")
                return

            prompt = f"""
            Read the official opportunity notice and student profile.

            Extract:
            1. Opportunity name
            2. Eligibility criteria
            3. Required documents
            4. Application deadline
            5. Application checklist

            Compare the student's profile with each criterion.

            Use MATCH / NOT MATCH / NOT ENOUGH INFORMATION.
            Never invent missing information.

            NOTICE:
            {notice[:12000]}

            STUDENT PROFILE:
            {profile}
            """

            with st.spinner("Checking eligibility..."):
                result = ask_ai(prompt)

            st.subheader("📊 Eligibility Analysis")
            st.markdown(result)

        except Exception as e:
            st.error(f"Could not process notice: {e}")