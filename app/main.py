from contextlib import asynccontextmanager
from fastapi import FastAPI
from .database import engine, get_db, Base
from .routers import auth, links

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title='Link Shortener API', lifespan=lifespan)
app.include_router(auth.router)
app.include_router(links.router)