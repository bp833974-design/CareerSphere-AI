import streamlit as st
from pypdf import PdfReader
from modules.ai_helper import ask_ai
from urllib.parse import quote_plus
from urllib.request import Request, urlopen
from datetime import datetime, timedelta
import json
import re


# =====================================================
# PDF TEXT EXTRACTION
# =====================================================

def extract_pdf_text(file):
    reader = PdfReader(file)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


# =====================================================
# RESUME MATCHING
# =====================================================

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


# =====================================================
# YOUTH4WORK API INTEGRATION
# =====================================================

YOUTH4WORK_API = (
    "https://mcp.youth4work.com/api/v1/public/tools/search_jobs"
)


def search_youth4work_jobs(query):

    body = {
        "query": query,
        "type": "internship",
        "page": 1
    }

    request = Request(
        YOUTH4WORK_API,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json"
        },
        method="POST"
    )

    with urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data.get("results", [])


# =====================================================
# OPPORTUNITY RELEVANCE FILTER
# =====================================================

def filter_opportunities(jobs, days=30):

    unique_jobs = {}

    # Relevant job titles
    relevant_title_patterns = [
        r"\bdata scientist\b",
        r"\bdata science\b",
        r"\bdata analyst\b",
        r"\bdata analytics\b",
        r"\bdata engineer\b",
        r"\bmachine learning\b",
        r"\bdeep learning\b",
        r"\bartificial intelligence\b",
        r"\bai intern\b",
        r"\bml intern\b",
        r"\bpython developer\b",
        r"\bpython intern\b",
        r"\bsoftware developer\b",
        r"\bsoftware development\b",
        r"\bsoftware engineer\b",
        r"\bsoftware engineering\b",
        r"\bsde\b",
        r"\bbackend developer\b",
        r"\bbackend engineer\b",
        r"\bpower bi\b",
        r"\btableau\b",
        r"\bbusiness analyst\b",
        r"\banalytics intern\b",
        r"\btechnology intern\b"
    ]

    # Strong technical skills that support relevance
    strong_skill_keywords = [
        "machine learning",
        "deep learning",
        "artificial intelligence",
        "data science",
        "data analytics",
        "data analysis",
        "data engineering",
        "python",
        "sql",
        "pandas",
        "numpy",
        "power bi",
        "tableau",
        "scikit-learn",
        "tensorflow",
        "pytorch",
        "natural language processing",
        "computer vision",
        "software development",
        "programming",
        "algorithms"
    ]

    # Clearly unrelated job domains
    excluded_title_patterns = [
        r"\bharness\b",
        r"\bthermal simulation\b",
        r"\bmechanical engineer",
        r"\belectrical engineer",
        r"\bcivil engineer",
        r"\bautomotive design\b",
        r"\bproduction engineer",
        r"\bquality engineer",
        r"\bmanufacturing engineer",
        r"\bsite engineer",
        r"\bcad designer\b",
        r"\bstructural engineer",
        r"\bchemical engineer"
    ]

    cutoff_date = (
        datetime.now().date() - timedelta(days=days)
    )

    for job in jobs:

        job_id = str(job.get("id", ""))
        job_url = job.get("url", "")

        unique_id = job_id or job_url

        if not unique_id:
            continue

        title = str(job.get("title", ""))
        skills = job.get("skills", "")

        if isinstance(skills, list):
            skills_text = " ".join(str(skill) for skill in skills)
        else:
            skills_text = str(skills)

        title_lower = title.lower()
        searchable_text = (title + " " + skills_text).lower()

        # Reject clearly unrelated job titles
        is_excluded = any(
            re.search(pattern, title_lower)
            for pattern in excluded_title_patterns
        )

        if is_excluded:
            continue

        # Check whether the job title itself is relevant
        title_is_relevant = any(
            re.search(pattern, title_lower)
            for pattern in relevant_title_patterns
        )

        # Count relevant technical skills
        matched_skill_count = sum(
            1
            for keyword in strong_skill_keywords
            if keyword in searchable_text
        )

        # Accept a job if its title is relevant.
        # For generic internship titles, require at least
        # three relevant technical skills.
        is_relevant = (
            title_is_relevant
            or (
                "intern" in title_lower
                and matched_skill_count >= 3
            )
        )

        if not is_relevant:
            continue

        # Check posting date
        posted = job.get("posted", "")

        try:
            posted_date = datetime.strptime(
                str(posted)[:10],
                "%Y-%m-%d"
            ).date()

        except (ValueError, TypeError):
            continue

        if posted_date < cutoff_date:
            continue

        # Remove duplicate opportunities
        if unique_id not in unique_jobs:
            unique_jobs[unique_id] = job

    return sorted(
        unique_jobs.values(),
        key=lambda job: job.get("posted", ""),
        reverse=True
    )


# =====================================================
# OPPORTUNITY NAVIGATOR PAGE
# =====================================================

def opportunity_page():

    st.header("🎓 Opportunity Navigator")

    st.write(
        "Discover opportunities, check eligibility "
        "and match your resume with job requirements."
    )

    # =================================================
    # PART 1: STUDENT PROFILE
    # =================================================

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

    # =================================================
    # PART 2: EXISTING JOB SEARCH LINKS
    # =================================================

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

    # =================================================
    # PART 3: YOUTH4WORK OPPORTUNITY SEARCH
    # =================================================

    st.divider()

    st.subheader("🇮🇳 Indian Internship Recommendations")

    st.write(
        "Search India-focused internships in Python, "
        "Machine Learning, Data Science and related fields."
    )

    location_filter = st.selectbox(
        "Preferred Location",
        [
            "All India",
            "Bangalore",
            "Mumbai",
            "Pune",
            "Delhi",
            "Chennai",
            "Hyderabad",
            "Other Cities"
        ]
    )

    freshness = st.selectbox(
        "Show opportunities posted within",
        [7, 30, 60],
        index=1,
        format_func=lambda x: f"Last {x} days"
    )

    if st.button("Search Indian Internships", type="primary"):

        with st.spinner(
            "Searching Youth4work for internship opportunities..."
        ):

            try:

                queries = [
                    "python",
                    "data",
                    "machine learning",
                    "data science"
                ]

                if role.strip():
                    queries.append(role.strip())

                all_jobs = []
                errors = []

                for query in queries:

                    try:

                        results = search_youth4work_jobs(query)

                        all_jobs.extend(results)

                    except Exception as error:

                        errors.append(
                            f"{query}: {str(error)}"
                        )

                filtered_jobs = filter_opportunities(
                    all_jobs,
                    days=freshness
                )

                if location_filter != "All India":

                    if location_filter == "Other Cities":

                        major_cities = [
                            "Bangalore",
                            "Mumbai",
                            "Pune",
                            "Delhi",
                            "Chennai",
                            "Hyderabad"
                        ]

                        filtered_jobs = [
                            job for job in filtered_jobs
                            if job.get("city", "") not in major_cities
                        ]

                    else:

                        filtered_jobs = [
                            job for job in filtered_jobs
                            if location_filter.lower()
                            in str(job.get("city", "")).lower()
                        ]

                st.session_state["youth_jobs"] = filtered_jobs

                st.session_state["youth_search_errors"] = errors

            except Exception as e:

                st.error(
                    f"Could not retrieve opportunities: {e}"
                )

    # =================================================
    # DISPLAY OPPORTUNITY RESULTS
    # =================================================

    if "youth_jobs" in st.session_state:

        jobs = st.session_state["youth_jobs"]

        errors = st.session_state.get(
            "youth_search_errors", []
        )

        if errors:

            st.warning(
                "Some keyword searches could not be completed."
            )

        st.write(f"### Opportunities Found: {len(jobs)}")

        if not jobs:

            st.info(
                "No recent matching internships found. "
                "Try another location or a longer date range."
            )

        else:

            for job in jobs:

                title = job.get(
                    "title", "Opportunity"
                )

                company = job.get(
                    "company", "Company not specified"
                )

                city = job.get(
                    "city", "Location not specified"
                )

                posted = job.get(
                    "posted", "Date unavailable"
                )

                job_type = job.get(
                    "type", "Internship"
                )

                job_url = job.get("url", "")

                job_skills = job.get("skills", "")

                if isinstance(job_skills, list):
                    job_skills = ", ".join(
                        str(skill) for skill in job_skills
                    )

                with st.container(border=True):

                    st.markdown(f"### {title}")

                    st.write(f"**Company:** {company}")

                    st.write(f"**Location:** {city}")

                    st.write(f"**Type:** {str(job_type).title()}")

                    st.write(f"**Posted:** {posted}")

                    st.write(
                        f"**Required Skills:** {job_skills or 'Not specified'}"
                    )

                    if job_url:

                        st.markdown(
                            f"[View Original Opportunity and Apply]({job_url})"
                        )

            st.caption(
                "Opportunity data provided by Youth4work. "
                "Listings are subject to availability. "
                "Verify eligibility and application status "
                "on the original listing before applying."
            )

            st.markdown(
                "[Youth4work](https://www.youth4work.com/)"
            )

    # =================================================
    # PART 4: AI JOB MATCHING
    # =================================================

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

                    st.error(
                        "No readable text found in your resume."
                    )

                    return

                score, matched, missing = calculate_match_score(
                    resume_text,
                    job_description
                )

                st.subheader("📊 Resume Match Results")

                st.metric(
                    "Estimated Keyword Match",
                    f"{score}%"
                )

                st.progress(score / 100)

                st.caption(
                    "This is a simple keyword-overlap estimate, "
                    "not a professional ATS or hiring score."
                )

                col1, col2 = st.columns(2)

                with col1:

                    st.markdown("### ✅ Matching Keywords")

                    st.write(
                        ", ".join(matched)
                        if matched
                        else "No matches found."
                    )

                with col2:

                    st.markdown("### 📌 Missing Keywords")

                    st.write(
                        ", ".join(missing)
                        if missing
                        else "No missing keywords found."
                    )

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

                with st.spinner(
                    "AI is analyzing your job match..."
                ):

                    result = ask_ai(prompt)

                st.subheader(
                    "🧠 AI Career Recommendations"
                )

                st.markdown(result)

            except Exception as e:

                st.error(
                    f"Job matching failed: {e}"
                )

    # =================================================
    # PART 5: PDF ELIGIBILITY CHECKER
    # =================================================

    st.divider()

    st.subheader("📄 Check Opportunity Eligibility")

    st.write(
        "Upload an official internship or scholarship notice."
    )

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

                st.error(
                    "No readable text found in this PDF."
                )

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

            st.error(
                f"Could not process notice: {e}"
            )