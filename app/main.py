
from fastapi import FastAPI

from .controllers.controller import router

app = FastAPI()

app.include_router(router)


@app.get("/")
def home():
    return {
        "message": "Sign In Sign Up API is running successfully"
    }
