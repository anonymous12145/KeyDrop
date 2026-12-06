from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import Base, engine
from app.models import sharing, user  # noqa: F401  (import so tables are registered)
from app.routers import auth
from app.routers import auth, system
from app.routers import admin, auth, system

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="KeyDrop", lifespan=lifespan)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(system.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")


@app.get("/")
def root():
    return {"message": "KeyDrop is running"}