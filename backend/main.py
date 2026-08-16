from fastapi import FastAPI

from backend.routers.documents import router as documents_router
from backend.routers.ai import router as ai_router

app = FastAPI(
    title="Kamu AI Agent",
    description="Kamu evrak ve yazışma süreçleri için akıllı agent sistemi",
    version="1.0.0"
)


app.include_router(documents_router)
app.include_router(ai_router)

@app.get("/")
def root():
    return {
        "message": "Kamu AI Agent API çalışıyor."
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }