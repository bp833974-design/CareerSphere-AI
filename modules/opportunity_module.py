import streamlit as st
from pypdf import PdfReader
from modules.ai_helper import ask_ai

def opportunity_page():
    st.header("🎓 Opportunity Navigator")
    st.write("Upload an official scholarship or internship notice to extract requirements.")
    file = st.file_uploader("Upload opportunity notice (PDF)", type=["pdf"], key="opp_pdf")
    profile = st.text_area("Student profile", placeholder="Degree, year, branch, CGPA/percentage, skills...")
    if file and st.button("Check Opportunity"):
        try:
            reader = PdfReader(file)
            notice = "\n".join(p.extract_text() or "" for p in reader.pages)
            prompt = f"""Read the official notice and student profile.
Extract opportunity name, eligibility criteria, documents, deadline (if stated),
and a checklist. Then compare profile with each criterion.
Use MATCH / NOT MATCH / NOT ENOUGH INFORMATION. Never guess missing facts.
NOTICE:
{notice[:12000]}
STUDENT PROFILE:
{profile}"""
            with st.spinner("Checking eligibility..."):
                st.markdown(ask_ai(prompt))
        except Exception as e:
            st.error(f"Could not process notice: {e}")
