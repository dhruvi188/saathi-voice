from fastapi import APIRouter
from app.api.routes import conversations, documents, grievances, hospitals, journey, memory, privacy, reference, voice

api_router = APIRouter()
api_router.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(memory.router, prefix="/memory", tags=["memory"])
api_router.include_router(journey.router, prefix="/journey", tags=["journey"])
api_router.include_router(hospitals.router, prefix="/hospitals", tags=["hospitals"])
api_router.include_router(grievances.router, prefix="/grievances", tags=["grievances"])
api_router.include_router(privacy.router, prefix="/me", tags=["privacy"])
api_router.include_router(voice.router, prefix="/voice", tags=["voice"])
api_router.include_router(reference.router, tags=["reference"])
