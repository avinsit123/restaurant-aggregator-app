from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router

app = FastAPI(title="Restaurant Finder")
app.include_router(router)
# Mounted last so the API routes match first
app.mount("/", StaticFiles(directory="static", html=True))
