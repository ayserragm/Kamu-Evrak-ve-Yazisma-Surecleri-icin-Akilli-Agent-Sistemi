from fastapi import FastAPI

app = FastAPI(title="Kamu AI Agent")


@app.get("/")
def root():
    return {
        "message": "Kamu AI Agent API çalışıyor."
    }


@app.get("/health")
def health():
    return {
        "status": "ok"
    }