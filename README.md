# CareerSphere AI (beginner MVP)

## Setup
1. Install Python 3.11/3.12, VS Code and Git.
2. Open this folder in VS Code.
3. Create environment: `python -m venv venv`
4. Activate on Windows: `venv\Scripts\activate`
5. Install: `pip install -r requirements.txt`
6. Copy `.env.example` to `.env` and add your API key.
7. Run: `streamlit run app.py`

## Team split
- Bhumika: `modules/resume_module.py`, `modules/opportunity_module.py`, `modules/chat_module.py`
- Sakshi: `modules/interview_module.py`, and help with `modules/ai_helper.py`
- Shared: `app.py`, GitHub integration, testing and deployment.

## Notes
This is a student project MVP. Validate extracted document details against the official source.
API usage may incur costs. Never commit `.env` to GitHub.
