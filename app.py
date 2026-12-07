
import streamlit as st

from modules.resume_module import resume_page
from modules.opportunity_module import opportunity_page
from modules.interview_module import interview_page
from modules.chat_module import chat_page

# Page configuration
st.set_page_config(
    page_title="CareerSphere AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom styling
st.markdown("""
<style>

/* Main background */
.stApp {
    background: linear-gradient(135deg, #0b1020, #111a30);
    color: #f1f5f9;
}

/* Main content spacing */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #10182b;
    border-right: 1px solid #273451;
}

/* Sidebar text */
[data-testid="stSidebar"] p {
    color: #dbe4f0;
    font-size: 15px;
}

/* Headings */
h1, h2, h3 {
    color: #f8fafc !important;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #17243b;
    border: 1px solid #344565;
    padding: 20px;
    border-radius: 14px;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(90deg, #7c3aed, #4f46e5);
    color: white;
    border: none;
    border-radius: 9px;
    padding: 0.55rem 1.2rem;
    font-weight: 600;
    transition: 0.2s;
}

.stButton > button:hover {
    background: linear-gradient(90deg, #6d28d9, #4338ca);
    color: white;
    border: none;
    transform: translateY(-2px);
}

/* Input fields */
.stTextInput input, .stTextArea textarea {
    background-color: #17243b;
    color: white;
    border-radius: 8px;
}

/* Dashboard cards */
.feature-card {
    background: #17243b;
    border: 1px solid #344565;
    border-radius: 16px;
    padding: 22px;
    min-height: 155px;
    margin-bottom: 16px;
}

.feature-card h3 {
    color: #c4b5fd !important;
    margin-bottom: 10px;
    font-size: 20px;
}

.feature-card p {
    color: #cbd5e1;
    font-size: 14px;
    line-height: 1.6;
}

/* Welcome banner */
.hero {
    background: linear-gradient(120deg, #312e81, #5b21b6, #3730a3);
    border-radius: 20px;
    padding: 35px;
    margin-bottom: 28px;
    border: 1px solid #6d5bd0;
}

.hero h1 {
    color: white !important;
    font-size: 34px;
    margin-bottom: 10px;
}

.hero p {
    color: #e0e7ff;
    font-size: 16px;
}

/* Divider */
hr {
    border-color: #344565;
}

</style>
""", unsafe_allow_html=True)


# Sidebar branding
st.sidebar.markdown("""
<div style="text-align:center; padding:15px 5px 25px;">
    <div style="font-size:42px;">🎓</div>
    <h2 style="margin:5px 0; color:#c4b5fd;">
        CareerSphere AI
    </h2>
    <p style="font-size:12px; color:#94a3b8;">
        Your Intelligent Career Companion
    </p>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("---")

st.sidebar.markdown("### Navigation")

page = st.sidebar.radio(
    "Explore Modules",
    [
        "Dashboard",
        "Resume Analyzer",
        "Opportunity Navigator",
        "Voice AI Interview",
        "Career RAG Chatbot"
    ],
    label_visibility="collapsed"
)

st.sidebar.markdown("---")

st.sidebar.markdown("""
<div style="padding:10px; text-align:center;">
    <p style="color:#94a3b8; font-size:12px;">
        Powered by AI • Built for Your Career
    </p>
</div>
""", unsafe_allow_html=True)


# Dashboard
if page == "Dashboard":

    st.markdown("""
    <div class="hero">
        <h1>Welcome to CareerSphere AI 👋</h1>
        <p>
            Your intelligent companion for career growth,
            resume improvement, job discovery and interview preparation.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("## Explore Your Career Tools")
    st.write("Everything you need to prepare for your professional journey.")

    # Feature cards
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("""
        <div class="feature-card">
            <h3>📄 Resume Analyzer</h3>
            <p>
                Analyze your resume, identify skill gaps and
                improve your profile for placement opportunities.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="feature-card">
            <h3>🎙️ Voice AI Interview</h3>
            <p>
                Practice interviews using voice-based AI questions,
                answer evaluation and personalized feedback.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="feature-card">
            <h3>💼 Opportunity Navigator</h3>
            <p>
                Explore career opportunities, internships and
                job recommendations.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="feature-card">
            <h3>🤖 Career RAG Chatbot</h3>
            <p>
                Ask career-related questions and get AI-powered
                assistance using your available documents.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("## Your Career Preparation Hub")

    m1, m2, m3 = st.columns(3)

    m1.metric("AI Modules", "4")
    m2.metric("Interview Mode", "Voice")
    m3.metric("Career Assistance", "AI Powered")

    st.info("💡 Start your journey by uploading your resume in Resume Analyzer.")


# Other modules
elif page == "Resume Analyzer":
    resume_page()

elif page == "Opportunity Navigator":
    opportunity_page()

elif page == "Voice AI Interview":
    interview_page()

elif page == "Career RAG Chatbot":
    chat_page()
