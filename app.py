import streamlit as st
from modules.resume_module import resume_page
from modules.opportunity_module import opportunity_page
from modules.interview_module import interview_page
from modules.chat_module import chat_page

st.set_page_config(page_title="CareerSphere AI", page_icon="🎓", layout="wide")
st.title("🎓 CareerSphere AI")
st.caption("Your AI-powered career, opportunity and interview companion")

page = st.sidebar.radio("Navigate", [
    "Dashboard", "Resume Analyzer", "Opportunity Navigator",
    "Voice AI Interview", "Career RAG Chatbot"
])

if page == "Dashboard":
    st.header("Welcome to CareerSphere AI")
    st.write("Discover opportunities, understand your skills and prepare for placements.")
    c1, c2, c3 = st.columns(3)
    c1.metric("AI Modules", "4")
    c2.metric("Interview Mode", "Voice")
    c3.metric("Document Q&A", "RAG")
    st.info("Start by uploading your resume in the Resume Analyzer.")
elif page == "Resume Analyzer":
    resume_page()
elif page == "Opportunity Navigator":
    opportunity_page()
elif page == "Voice AI Interview":
    interview_page()
else:
    chat_page()
