from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(title="Local PDF Search Agent")
app.include_router(router)
