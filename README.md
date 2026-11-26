# AI Data Quality Studio

An enterprise-grade, AI-powered data profiling, classification, and cleansing platform.

---

## 🏗️ Architecture

```
ai-data-profiler/
├── backend/
│   ├── main.py                # FastAPI entry point & CORS
│   ├── config.py              # Configurations & penalties
│   ├── api/                   # API Routers (upload, analysis, reports)
│   ├── services/              # Business logic (file, profiling, classification, cleansing, ai)
│   ├── models/                # Pydantic data schemas
│   ├── utils/                 # Validators & helpers
│   └── storage/               # In-memory/Disk storage (uploads, processed, reports)
├── frontend/
│   ├── src/
│   │   ├── components/        # UI Components (Sidebar, Header, UploadBox, IssueTable, DataTable)
│   │   ├── pages/             # Pages (Dashboard, Upload, Profiling, Classification, Cleansing, Preview, Reports)
│   │   ├── services/          # Axios API client
│   │   ├── hooks/             # Custom state management hooks
│   │   └── types/             # TypeScript definitions
│   ├── tailwind.config.js     # Tailwind v3 setup
│   └── package.json
└── data/
    └── generate_sample.py     # Dirty dataset generator script
```

---

## ⚡ Quick Start Instructions

### 1. Start Backend API (FastAPI)

```bash
# Install Python dependencies
pip install -r backend/requirements.txt

# Run FastAPI backend server
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

The backend server runs at `http://127.0.0.1:8000`.

### 2. Start Frontend UI (React + Vite + Tailwind CSS)

```bash
cd frontend
npm install
npm run dev
```

The frontend application runs at `http://localhost:5173`.

---

## ⚙️ Environment Variables (`.env.example`)

```env
# Server configuration
MAX_FILE_SIZE_MB=50

# Optional LLM Configuration
# If left blank, system falls back to rule-based & statistical inference logic
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o
```

---

## 🚀 Cloud Deployment Guide

### Deploy Backend on Render

1. Log in to [Render](https://render.com/) and click **New +** $\rightarrow$ **Web Service**.
2. Connect your GitHub repository: `https://github.com/pranjali1907/Data_Profiling.git`.
3. Configure settings:
   - **Name:** `data-profiling-backend`
   - **Environment:** `Python 3`
   - **Region:** Any (e.g. Oregon or Frankfurt)
   - **Branch:** `main`
   - **Root Directory:** Leave blank (or `.`)
   - **Build Command:** `pip install -r backend/requirements.txt`
   - **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
4. Click **Create Web Service**.
5. Once deployed, copy your Render service URL (e.g., `https://data-profiling-backend.onrender.com`).

---

### Deploy Frontend on Vercel

1. Log in to [Vercel](https://vercel.com/) and click **Add New...** $\rightarrow$ **Project**.
2. Import the GitHub repository: `pranjali1907/Data_Profiling`.
3. Configure Project Settings:
   - **Framework Preset:** `Vite`
   - **Root Directory:** Click Edit and select `frontend`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
4. Add **Environment Variables**:
   - **Key:** `VITE_API_BASE_URL`
   - **Value:** Your Render backend URL (e.g., `https://data-profiling-backend.onrender.com`)
5. Click **Deploy**.

---

## 🧪 Testing with Dirty Sample Data

To generate a sample dirty dataset:

```bash
python data/generate_sample.py
```

This creates `data/crm_contacts_dirty.csv`, containing missing values, duplicate rows, whitespace issues, casing discrepancies (`mumbai`/`Mumbai`/`MUMBAI`), invalid email formats, and numeric outliers. Upload this file via the frontend UI to test the full pipeline.
