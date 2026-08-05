from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from z2.config import settings
from z2.database import create_all_tables, dispose_database, init_database
from z2.routes import auth_routes, notes


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database(settings.database_url)
    create_all_tables()
    try:
        yield
    finally:
        dispose_database()


app = FastAPI(
    title="Z2 Notes API",
    description="A backend-only notes API with validation, JWT auth, database migrations, tests, and OpenAPI docs",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_routes.router)
app.include_router(notes.router)


@app.get("/", tags=["Root"])
def root():
    return {"message": "Z2 Notes API", "docs": "/docs"}