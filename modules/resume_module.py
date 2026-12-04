import streamlit as st
from pypdf import PdfReader
from modules.ai_helper import ask_ai

def extract_pdf_text(uploaded_file):
    reader = PdfReader(uploaded_file)
    return "\\n".join(page.extract_text() or "" for page in reader.pages)

def resume_page():
    st.header("📄 AI Resume Analyzer")
    file = st.file_uploader("Upload your resume (PDF)", type=["pdf"])
    if file:
        if st.button("Analyze Resume"):
            try:
                text = extract_pdf_text(file)
                if not text.strip():
                    st.error("No readable text found. Try a text-based PDF.")
                    return
                st.session_state["resume_text"] = text
                prompt = f"""You are a helpful resume coach. Analyze this resume.
Give: (1) short profile summary, (2) skills found, (3) strengths,
(4) improvement suggestions, (5) suggested entry-level roles.
Do not invent experience. Be supportive and specific.
RESUME:
{text[:12000]}"""
                with st.spinner("Analyzing resume..."):
                    result = ask_ai(prompt)
                st.markdown(result)
            except Exception as e:
                st.error(f"Could not analyze resume: {e}")
