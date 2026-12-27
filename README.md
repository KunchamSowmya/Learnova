# Learnova – Student Learning and Performance Analytics Platform

Learnova is a full-stack learning platform for three roles: Admin, Instructor and Student. It is built with React/Vite, FastAPI, SQLAlchemy and MySQL (SQLite can be used for a quick local demonstration). The platform supports course enrollment, learning materials, AI-assisted MCQ creation, instructor question review, timed assessments, automatic grading, result release, topic-wise performance and learning recommendations.

## Project structure

```text
Learnova/
├── backend/
│   ├── app/
│   │   ├── routers/       # Auth, admin, instructor, student, courses, materials, assessments, recommendations
│   │   ├── services/      # AI question generation and grading support
│   │   ├── models.py      # SQLAlchemy database models
│   │   ├── schemas.py     # Pydantic request/response validation
│   │   ├── security.py    # JWT authentication, password hashing and RBAC
│   │   └── main.py        # FastAPI application
│   ├── tests/             # Backend unit tests
│   ├── uploads/           # Runtime material storage; keep private
│   ├── create_admin.py
│   └── seed_demo_data.py
├── frontend/learnova-ui/  # React + Vite client
└── docs/                  # Requirement checklist and AI usage declaration template
```

## Features

### Admin
- View platform totals, submissions, released results, pass/fail counts and average score.
- Create student/instructor accounts, search/filter users, edit profile details and activate/deactivate accounts.
- View all courses and assign/reassign active instructors.
- Monitor all assessments across the platform, including publication/result-release state and submitted, in-progress and expired attempts.

### Instructor
- Create and manage own courses.
- Upload, list and delete learning materials; students enrolled in the course can access authorized resources.
- Create timed assessments with total and passing marks.
- Generate AI question drafts or add MCQs manually; edit, delete, approve or reject draft questions.
- Publish only when all questions are approved and their marks add up to the assessment total.
- Release results after publication and view course/topic analytics.

### Student
- Browse and enroll in courses; access only enrolled course materials and assessments.
- Start/resume a timed assessment; the server enforces the deadline and prevents a second attempt.
- Submit MCQ answers for automatic grading.
- View released results, progress and topic-wise performance.
- Receive learning recommendations for topics that need improvement.

## Local setup

### 1. Prerequisites
- Python 3.10 or later.
- Node.js 20.19+ or 22.12+ recommended for the current Vite toolchain.
- MySQL 8+ (recommended) or SQLite for a quick local demo.

### 2. Backend setup (Windows PowerShell)

```powershell
cd Learnova\backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r ..\requirements.txt
Copy-Item ..\.env.example .env
```

Edit `backend/.env`. For MySQL, create a database and a dedicated database user:

```sql
CREATE DATABASE learnova_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'learnova_user'@'localhost' IDENTIFIED BY 'your-strong-password';
GRANT ALL PRIVILEGES ON learnova_db.* TO 'learnova_user'@'localhost';
FLUSH PRIVILEGES;
```

Set `DATABASE_URL` in `backend/.env` to:

```text
mysql+pymysql://learnova_user:your-strong-password@localhost:3306/learnova_db
```

Set `SECRET_KEY` to a unique random value of at least 32 characters. Keep `.env` private. For SQLite, uncomment the SQLite `DATABASE_URL` example in the root `.env.example` instead.

Create a normal admin account interactively:

```powershell
python create_admin.py
```

Or load fictional demo accounts and sample learning data:

```powershell
python seed_demo_data.py
```

The demo seeder creates these accounts (same password for all):

| Role | Email | Password |
|---|---|---|
| Admin | `admin@learnova.demo` | `LearnovaDemo!2026` |
| Instructor | `instructor@learnova.demo` | `LearnovaDemo!2026` |
| Student | `student@learnova.demo` | `LearnovaDemo!2026` |

**Demo credentials are for local evaluation only. Change/remove them before deployment.** The seed script creates fictional users, a Python course, a published assessment, an attempt/result and a recommendation.

Start the backend from the `backend` directory:

```powershell
uvicorn app.main:app --reload
```

- API: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`
- Database health: `http://127.0.0.1:8000/health/database`

### 3. Frontend setup

Open a second terminal:

```powershell
cd Learnova\frontend\learnova-ui
npm install
Copy-Item .env.example .env.local
```

Set `VITE_API_URL=http://127.0.0.1:8000` in `.env.local`, then:

```powershell
npm run dev
```

Open `http://localhost:5173`.

Production frontend check:

```powershell
npm run build
```

Backend syntax check and tests:

```powershell
cd Learnova\backend
python -m compileall -q app
python -m pytest -q
```

## AI question generation

The backend supports Gemini through `GEMINI_API_KEY`. Keep the key only in `backend/.env` or the hosting provider's private environment settings; never use a `VITE_` variable for a secret.

`AI_DEMO_FALLBACK=true` permits a clearly identified local fallback when Gemini is not configured. The fallback is template-based demonstration content, not genuine model-generated subject-matter questions. Instructors must review questions before publication. For an evaluator-facing deployment, verify the configured AI provider works without requiring the evaluator to supply a personal key, and document the actual AI setup honestly.

## Security and data handling

- Passwords are hashed; JWT authentication and role checks protect API routes.
- Student course access is restricted to enrolled courses.
- Correct answers are excluded from student attempt-question responses and results remain hidden until the instructor releases them.
- Assessment deadlines are enforced by the backend, not only by the browser timer.
- Uploads are type/size validated and access checked. The local `uploads` directory is not a substitute for durable private object storage in production.
- `.env`, local database files, virtual environments, `node_modules`, and runtime uploads should not be committed.
- The current app creates tables from SQLAlchemy models on startup. For production schema evolution, introduce Alembic migrations and take backups before changes.

## Deployment outline

Deploy the API and frontend separately. Use a managed MySQL database, HTTPS, persistent private/object storage for uploaded materials, a unique production `SECRET_KEY`, exact frontend `CORS_ORIGINS`, and a backend-only Gemini key. Configure environment variables in the hosting provider; do not commit credentials. Verify API health, login for each role, file upload/download, assessment timing, result release and recommendations against the deployed database.

## Submission checklist and known external tasks

See [`docs/REQUIREMENTS_CHECKLIST.md`](docs/REQUIREMENTS_CHECKLIST.md) for the assignment-by-assignment mapping and remaining candidate-owned submission steps. The package cannot create your public GitHub repository, deployed URL, personal test credentials, full name/roll number or narrated demonstration video. Complete those items yourself and replace the AI declaration template in `docs/AI_USAGE_DECLARATION.md` with an accurate statement.

This archive is an updated development package, not a claim that production deployment or evaluator acceptance has already been completed. Test it in your own Windows/MySQL environment before submitting.
