from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import CORS_ORIGINS
from app.db import init_db
from app.limiter import limiter
from app.routes import auth, speaking
from app.services.auth import seed_admin_if_needed

app = FastAPI(
    title="IELTS Speaking Practice API",
    description="API for admin management and IELTS speaking practice questions",
    version="2.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(speaking.router)
app.include_router(auth.router)


@app.on_event("startup")
async def startup_event():
    init_db()
    seed_admin_if_needed()


@app.get("/health")
async def health_check():
    return {"status": "ok"}
