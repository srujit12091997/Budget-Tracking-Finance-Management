from fastapi import APIRouter

from app.api import auth, categories, chat, feedback, health, ingest, insights, retrieval, transactions


api_router = APIRouter(prefix="/v1")
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(ingest.router, tags=["ingest"])
api_router.include_router(categories.router, tags=["categories"])
api_router.include_router(transactions.router, tags=["transactions"])
api_router.include_router(insights.router, tags=["insights"])
api_router.include_router(retrieval.router, tags=["retrieval"])
api_router.include_router(chat.router, tags=["chat"])
api_router.include_router(feedback.router, tags=["feedback"])
