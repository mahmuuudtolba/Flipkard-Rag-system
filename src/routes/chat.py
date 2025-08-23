from fastapi import FastAPI , APIRouter , Request
from src.config import Settings , get_settings
from src.routes.schemes.chat import ChatRequest , ChatResponse  
from prometheus_client import Counter, generate_latest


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
async def clear_chat_history(session_id: str , request  :Request):
    """Clear chat history for a session"""
    
    try:
        rag_chain =  request.app.state.rag_chain 
        rag_chain.clear_history(session_id)
        return {"message": f"Chat history cleared for session {session_id}", "status": "success"}
    except Exception as e:
        print(f"❌ Error clearing history: {e}")
        return {"error": "Failed to clear history", "status": "error"}

@chat_router.get("/chat/{session_id}/history")
async def get_chat_history(session_id: str , request  :Request):
    """Get chat history for a session"""

    
    try:
        rag_chain =  request.app.state.rag_chain 
        history = rag_chain.get_history(session_id)
        return {"history": history, "session_id": session_id, "status": "success"}
    except Exception as e:
        print(f"❌ Error getting history: {e}")
        return {"error": "Failed to get history", "status": "error"}
    

@chat_router.post("/chat")
async def chat(chat_request: ChatRequest , request  :Request ):
    try:
        rag_chain =  request.app.state.rag_chain 
        response = rag_chain.chat(query=chat_request.message, session_id=chat_request.session_id)
        REQUEST_COUNTER.inc()
        return ChatResponse(
            response=response,
            session_id=chat_request.session_id
        )
    except Exception as e:
        print(f"❌ Error processing chat request: {e}")
        return Exception(
            error="Internal server error occurred"
        )
    

