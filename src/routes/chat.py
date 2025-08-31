from fastapi import FastAPI, APIRouter, Request, Depends, HTTPException
from src.config import Settings, get_settings
from src.routes.schemes.chat import ChatRequest, ChatResponse, ErrorResponse
from prometheus_client import Counter, generate_latest
from src.utils.logger import get_logger
from src.utils.custom_exception import CustomException
from src.routes.auth import get_current_user

logger = get_logger(__name__)

chat_router = APIRouter(
    prefix = "/api/v1",
    tags=['api_v1']
)

REQUEST_COUNTER = Counter("http_requests_total", "Total HTTP Request")
RESPONSE_COUNTER = Counter("chat_requests_total", "Number of chat requests")
TOKEN_SENT_COUNTER = Counter(
    "rag_tokens_sent_total",
    "Total number of tokens sent to the model"
)
TOKEN_RECEIVED_COUNTER = Counter(
    "rag_tokens_received_total",
    "Total number of tokens received from the model"
)


@chat_router.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest()

@chat_router.delete("/chat/{session_id}")
async def clear_chat_history(
    session_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Clear chat history for a session"""
    try:
        logger.info(f"Clearing chat history for session: {session_id} and user: {current_user['id']}")
        rag_chain = request.app.state.rag_chain
        await rag_chain.clear_history(session_id, current_user['id'])
        return {"message": f"Chat history cleared for session {session_id}", "status": "success"}
    except Exception as e:
        logger.error(f"Error clearing history for session: {session_id}")
        raise CustomException(f"Failed to clear history for session: {session_id}", e)

@chat_router.get("/chat/{session_id}/history")
async def get_chat_history(
    session_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Get chat history for a session"""

    
    try:
        logger.info(f"Getting chat history for session: {session_id}")
        rag_chain =  request.app.state.rag_chain 
        history = await rag_chain.get_history(session_id)
        return {"history": history, "session_id": session_id, "status": "success"}
    except Exception as e:
        logger.error(f"Error getting history for session: {session_id}")
        raise CustomException(f"Failed to get history for session: {session_id}", e)
    

@chat_router.post("/chat")
async def chat(
    chat_request: ChatRequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    try:
        logger.info(f"Processing chat request for session: {chat_request.session_id} and user: {current_user['id']}")
        rag_chain = request.app.state.rag_chain
        response = await rag_chain.chat(
            query=chat_request.message,
            session_id=chat_request.session_id,
            user_id=current_user['id']
        )
        REQUEST_COUNTER.inc()
        return ChatResponse(
            response=response,
            session_id=chat_request.session_id
        )
    except Exception as e:
        logger.error(f"Error processing chat request for session: {chat_request.session_id}")
        raise CustomException(f"Failed to process chat request for session: {chat_request.session_id}", e)