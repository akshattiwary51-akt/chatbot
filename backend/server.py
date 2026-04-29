"""HelpDesk AI main FastAPI server."""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI
from starlette.middleware.cors import CORSMiddleware

from db import ensure_indexes, init_db, seed_admin, seed_demo_data, shutdown_db
from routes import admin as admin_routes
from routes import auth as auth_routes
from routes import chat as chat_routes
from routes import tickets as tickets_routes
from routes import ws as ws_routes

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("helpdesk")

app = FastAPI(title="HelpDesk AI", version="1.0.0")

api_router = APIRouter(prefix="/api")
api_router.include_router(auth_routes.router)
api_router.include_router(chat_routes.router)
api_router.include_router(tickets_routes.router)
api_router.include_router(admin_routes.router)
api_router.include_router(ws_routes.router)


@api_router.get("/")
async def root():
    return {"service": "HelpDesk AI", "status": "ok"}


@api_router.get("/health")
async def health():
    return {"status": "healthy"}


app.include_router(api_router)

raw_origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
allow_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=allow_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_start():
    init_db()
    try:
        await ensure_indexes()
        await seed_admin()
        await seed_demo_data()
        logger.info("HelpDesk AI ready. Admin=%s", os.environ.get("ADMIN_EMAIL"))
    except Exception as exc:
        fallback_url = os.environ.get("MONGO_FALLBACK_URL", "mongodb://127.0.0.1:27017")
        if fallback_url and fallback_url != os.environ.get("MONGO_URL"):
            logger.warning("Primary Mongo connection failed (%s). Trying fallback: %s", exc, fallback_url)
            init_db(fallback_url)
            await ensure_indexes()
            await seed_admin()
            await seed_demo_data()
            logger.info("HelpDesk AI ready using fallback Mongo. Admin=%s", os.environ.get("ADMIN_EMAIL"))
        else:
            raise


@app.on_event("shutdown")
async def on_stop():
    await shutdown_db()
