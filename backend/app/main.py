from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from .database import engine, Base, get_db
from .models import User  # Import models to register them with Base
import contextlib

from .auth import router as auth_router
from .courses import router as courses_router
from .career import router as career_router
from .tutor import router as tutor_router



@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(lifespan=lifespan)

origins = [
    "http://localhost:3000",
    "http://localhost:8000",
    "http://localhost:8090",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(courses_router)
app.include_router(career_router)
app.include_router(tutor_router)




@app.get("/")
def read_root():
    return {"message": "Welcome to AI Learning LMS API"}

@app.get("/health")
def health_check():
    return {"status": "ok"}
