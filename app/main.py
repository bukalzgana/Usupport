from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.mongo import connect_to_mongo, close_mongo_connection
from app.routers import auth as auth_router
from app.routers import users as users_router
from app.routers import tickets as tickets_router

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    await connect_to_mongo()

@app.on_event("shutdown")
async def shutdown():
    await close_mongo_connection()

app.include_router(auth_router.router)
app.include_router(users_router.router)
app.include_router(tickets_router.router)

@app.get("/")
async def root():
    return {"app": settings.APP_NAME, "env": settings.APP_ENV}
