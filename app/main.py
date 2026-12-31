
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.predefined_queries import PREDEFINED_QUERIES


app = FastAPI(
    title="NL2SQL Analytics Copilot",
    description="AI-powered natural language to SQL analytics",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://YOUR-VERCEL-DOMAIN.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/samples")
def samples() -> list[str]:
    return list(PREDEFINED_QUERIES)
