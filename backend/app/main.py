from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .database import init_db
from .routes import auth_router, content_router, accounts_router, reply_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database on startup (for OAuth tokens)
    await init_db()
    yield


app = FastAPI(
    title="Epstein Corollary",
    description="Track and engage with Epstein-related content across YouTube and Reddit",
    version="1.0.0",
    lifespan=lifespan
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5173", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/api")
app.include_router(content_router, prefix="/api")
app.include_router(accounts_router, prefix="/api")
app.include_router(reply_router, prefix="/api")


@app.get("/")
async def root():
    return {"message": "Epstein Corollary API", "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
