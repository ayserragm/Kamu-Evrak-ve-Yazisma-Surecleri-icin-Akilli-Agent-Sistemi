from fastapi import FastAPI

from backend.routers.documents import router as documents_router
from backend.routers.ai import router as ai_router
from backend.routers.agents import router as agents_router
from backend.routers.tasks import router as tasks_router

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Kamu AI Agent",
    description="Kamu evrak ve yazışma süreçleri için akıllı agent sistemi",
    version="1.0.0"
)

# Geliştirme ortamı ve frontend için CORS desteği
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(documents_router)
app.include_router(ai_router)
app.include_router(agents_router)
app.include_router(tasks_router)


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