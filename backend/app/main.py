import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from .api import admin, auth, public, restorations
from .config import get_settings
from .database import SessionLocal, init_db
from .models import AdminUser
from .security import hash_password

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
settings = get_settings()


def ensure_admin() -> None:
    with SessionLocal() as db:
        if not db.scalar(select(AdminUser).where(AdminUser.username == settings.admin_username)):
            db.add(AdminUser(username=settings.admin_username, password_hash=hash_password(settings.admin_password)))
            db.commit()
    if settings.environment != "development" and settings.admin_password == "admin12345":
        logging.getLogger(__name__).warning("Default admin password in use - change ADMIN_PASSWORD!")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_create_tables:
        init_db()
    ensure_admin()
    if settings.seed_on_startup:
        from .seed import seed_if_empty
        seed_if_empty()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan,
              description="Backend for the Deep Vision-Based Heritage Artifact Restoration and Virtual Tour System.")

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

p = settings.api_prefix
app.include_router(public.router, prefix=p)
app.include_router(restorations.router, prefix=p)
app.include_router(auth.router, prefix=p)
app.include_router(admin.router, prefix=p)
app.mount("/media", StaticFiles(directory=settings.storage_dir), name="media")
