# SmartClass — Intelligent Timetable Generation, Substitute Allocation & RAG Policy Assistant

## Project Architecture
1. **Frontend (rontend/)**: Admin & Teacher web portal (login.html, dashboard.html, bsence.html, llocation_result.html, 	eacher_dashboard.html) featuring credit-weighted timetable generation, slot approval/disapproval, two-way substitution notifications, faculty workload bars, and an embedded RAG Policy Assistant.
2. **Main Backend (ackend/)**: Flask REST API (port 5000) with OR-Tools CP-SAT global clash-free timetable solver, substitute teacher recommendation engine, MySQL ORM, and RAG API gateway (/api/policy/*).
3. **RAG Policy Assistant (ag_policy_assistant/)**: FastAPI + ChromaDB + Gemini microservice (port 8001) grounding institutional policy queries in uploaded policy PDFs.
4. **Database (database/)**: MySQL relational database (smartclass_db) storing faculty, subjects, semesters, sections, curriculum credits, timetables, leaves, and substitutions.

## Setup & Run Instructions
### 1. Database Setup (MySQL)
- Create database smartclass_db in MySQL.
- Copy ackend/.env.example to ackend/.env and configure DB_USER, DB_PASSWORD, DB_NAME=smartclass_db, and RAG_SERVICE_URL=http://127.0.0.1:8001.

### 2. Start RAG Policy Service (Port 8001)
`ash
cd rag_policy_assistant
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
# Copy .env.example to .env and set GEMINI_API_KEY and GEMINI_MODEL=gemini-3.5-flash-lite
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
`

### 3. Start SmartClass Flask Backend (Port 5000)
`ash
cd backend
pip install -r requirements.txt requests
python app.py
`

### 4. Start Frontend Web Portal (Port 5500)
`ash
cd frontend
python -m http.server 5500
`
Open http://localhost:5500/login.html in your browser.
