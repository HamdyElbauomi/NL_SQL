from fastapi import APIRouter
from app.api.v1.routes import auth, queries, admin, connections

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(connections.router)
api_router.include_router(queries.router)
api_router.include_router(admin.router)
