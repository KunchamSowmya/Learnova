# Learnova updated package – start here

1. Extract this ZIP to a new folder. Do not overwrite your existing Learnova folder until you have backed it up.
2. Read `README.md` for MySQL setup and frontend/backend startup commands.
3. Configure `backend/.env` from the root `.env.example` and set a private random `SECRET_KEY`.
4. From `backend`, run `python seed_demo_data.py` to create fictional demo accounts and sample records.
5. Start the API with `uvicorn app.main:app --reload`.
6. In another terminal, run `npm install` and `npm run dev` inside `frontend/learnova-ui`.
7. Sign in with one of the demo accounts listed in `README.md`.
8. Read `docs/REQUIREMENTS_CHECKLIST.md` and `docs/VALIDATION_REPORT.md` before submission.

This ZIP is a new working copy. It does not contain your existing `.env`, database, private uploads, `node_modules` or virtual environment. Those are intentionally excluded.
