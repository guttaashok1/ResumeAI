from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, resumes, optimize, jobs, billing, users

app = FastAPI(
    title="Upwell API",
    description="AI-powered resume optimizer and live job matching platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Sentry (prod only)
if settings.sentry_dsn and settings.environment == "production":
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        integrations=[FastApiIntegration()],
        traces_sample_rate=0.1,
    )

# Routes
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(resumes.router)
app.include_router(optimize.router)
app.include_router(jobs.router)
app.include_router(billing.router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "version": "1.0.0", "environment": settings.environment}


@app.get("/")
def root():
    return {"message": "Upwell API", "docs": "/docs"}
