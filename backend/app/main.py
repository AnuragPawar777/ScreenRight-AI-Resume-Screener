from fastapi import FastAPI
from app.routes import upload, scoring

app = FastAPI()

app.include_router(upload.router)
app.include_router(scoring.router)


@app.get("/")
def home():
    return {"message": "AI Resume Screener Backend Running"}