from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .controllers.controller import router

app = FastAPI(title="Executive Event Management API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def home():
    return {
        "message": "Executive Event Management API is running successfully"
    }
