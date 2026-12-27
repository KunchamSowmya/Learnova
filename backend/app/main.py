import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.database import Base, engine
from app import models
from app.routers import auth, student, instructor, admin, courses, materials, assessments, recommendations

app = FastAPI(
    title="Learnova AI",
    description="Student Learning and Performance Analytics Platform",
    version="1.1.0",
)

origins = [origin.strip() for origin in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# Retained to support the current project schema. For production schema evolution,
# use migrations rather than relying on create_all for future model changes.
Base.metadata.create_all(bind=engine)
for router in (auth.router, student.router, instructor.router, admin.router,
               courses.router, materials.router, assessments.router,
               recommendations.router):
    app.include_router(router)

@app.get("/")
def home():
    return {"message": "Welcome to Learnova AI", "status": "Backend is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception:
        # Do not expose database URLs, credentials or raw driver errors.
        return {"status": "unhealthy", "database": "unavailable"}
