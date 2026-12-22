from contextlib import asynccontextmanager

from fastapi import FastAPI

from Admin.controllers.controller import router as admin_router
from Admin.service.service import seed_default_admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_default_admin()
    yield


app = FastAPI(title="Admin API", lifespan=lifespan)
app.include_router(admin_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}
