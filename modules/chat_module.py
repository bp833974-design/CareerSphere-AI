import streamlit as st
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from modules.ai_helper import ask_ai

def split_chunks(text, size=700):
    return [text[i:i+size] for i in range(0, len(text), size) if text[i:i+size].strip()]

def chat_page():
    st.header("💬 Career RAG Chatbot")
    st.caption("Upload a document and ask questions grounded in its content.")
    file = st.file_uploader("Upload PDF", type=["pdf"], key="rag_pdf")
    if file:
        reader = PdfReader(file)
        text = "\n".join(p.extract_text() or "" for p in reader.pages)
        chunks = split_chunks(text)
        if chunks:
            st.session_state.rag_chunks = chunks
            st.success(f"Loaded {len(chunks)} text chunks.")
        else:
            st.warning("No readable text found in this PDF.")
    question = st.text_input("Ask a question about the uploaded document")
    if question and st.button("Ask AI"):
        chunks = st.session_state.get("rag_chunks", [])
        if not chunks:
            st.warning("Upload a readable PDF first.")
            return
        try:
            vectorizer = TfidfVectorizer()
            matrix = vectorizer.fit_transform(chunks)
            q_vec = vectorizer.transform([question])
            scores = cosine_similarity(q_vec, matrix)[0]
            best = scores.argsort()[-3:][::-1]
            context = "\n\n".join(chunks[i] for i in best)
    
            prompt = f"""Answer the question using ONLY the provided context.
If the answer is not present, say that the document does not provide it.
Do not invent dates or eligibility rules.
Context: {context}
Question: {question}"""
            st.markdown(ask_ai(prompt))
            with st.expander("Retrieved document passages"):
                st.write(context)
        except Exception as e:
            st.error(f"Chat failed: {e}")
