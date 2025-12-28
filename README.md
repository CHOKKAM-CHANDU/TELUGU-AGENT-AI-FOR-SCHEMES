# 🛡️ Telugu Seva AI (formerly TeluGuard)

**Telugu Seva AI** is a premium, agentic AI system designed to help citizens of Andhra Pradesh and Telangana navigate government schemes in their native language. It features a modern bilingual interface, secure admin controls, and a "Truth-Anchor" RAG pipeline to ensure highly accurate, verified information.

## 🎯 Features

- **Premium UI**: Glassmorphism, smooth animations, and category-specific glows.
- **Side-by-Side Dashboard**: Optimized layout for desktops/laptops.
- **Secure Admin Portal**: Protected database viewer and indexing controls.
- **Truth-Anchor RAG**: Fact-checking pipeline using FAISS and Groq LLMs.
- **Detailed Scheme Intelligence**: Support for 50+ schemes with deep-dive data for top policies like Amma Vodi, Rythu Bharosa, and Pension Kanuka.
- **Bilingual Support**: Full Telugu and English interaction.

---

## 🚀 Quick Start (Using Docker)

The easiest way to run the entire project is using **Docker Compose**.

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running.
- A **Groq API Key** (Get one for free at [console.groq.com](https://console.groq.com/)).

### Setup

1. Create a `.env` file in the `backend/` directory and add your key:

   ```env
   GROQ_API_KEY=your_key_here
   ```

2. Run the application:

   ```bash
   docker-compose up --build
   ```

3. Access the application:
   - **Frontend**: [http://localhost:3000](http://localhost:3000)
   - **Backend API**: [http://localhost:8000](http://localhost:8000)
   - **Interactive API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 🛠️ Manual CLI Setup (Optional)

If you prefer running without Docker:

### 1. Backend Setup

```bash
cd backend
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Install deps:
pip install -r requirements.txt
# Start:
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend
# Use any static server (like live-server or npx serve)
npx serve . -p 3000
```

---

## 📂 Project Structure

- `frontend/`: Single Page Application (HTML/JS/CSS).
- `backend/`: FastAPI application with RAG logic.
  - `app/services/`: Core logic (LLM, Embedding, Verifier, RAG).
  - `data/raw/`: Place your PDF/JSON scheme data here.
- `docker-compose.yml`: Orchestration for the full stack.

---

## 🛡️ Admin Access

Access the Admin Dashboard at [http://localhost:3000/login.html](http://localhost:3000/login.html)

- **Default PIN**: `1234`

---

Developed with ❤️ for the citizens of AP.

how to run
"""cd c:\Users\CHANDU\OneDrive\Desktop\Project\backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"""
"""
cd c:\Users\CHANDU\OneDrive\Desktop\Project\frontend
npx.cmd serve . -p 3000"""