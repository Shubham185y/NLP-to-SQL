from fastapi import FastAPI

from app.api.routes import router
from app.core.predefined_queries import PREDEFINED_QUERIES



app = FastAPI(
    title="NL2SQL Analytics Copilot",
    description="AI-powered natural language to SQL analytics",
    version="0.1.0",
)

app.include_router(router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/samples")
def samples() -> list[str]:
    return list(PREDEFINED_QUERIES)