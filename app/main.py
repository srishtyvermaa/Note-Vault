
from fastapi import FastAPI
from sqlalchemy import text

from app.config import settings
from app.database import SessionDep
from app.routers import note, auth, user


app = FastAPI(title=settings.app_name, debug=settings.debug)

app.include_router(note.router)
app.include_router(auth.router)
app.include_router(user.router)


@app.get("/")
def root():
    return {"message": f"Hello, {settings.app_name}!"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db(db: SessionDep):
    mysql_db_version = db.execute(text("SELECT VERSION()")).scalar()
    return {"database": "ok", "mysql_version": mysql_db_version}
