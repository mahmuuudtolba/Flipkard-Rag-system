from fastapi import FastAPI
from src.rag_chain import RAGChainBuilder
from src.data_ingestion import DataIngester
from contextlib import asynccontextmanager
from src.routes import chat
from src.database import enable_pgvector, create_chat_history_table





@asynccontextmanager
async def lifespan(app: FastAPI):
    vector_store = DataIngester().ingest(load_existing=False)
    app.state.rag_chain = RAGChainBuilder(vector_store=vector_store)
    yield


app = FastAPI(title="RAG product recommender", lifespan=lifespan)

@app.on_event("startup")
async def startup_event():
    await enable_pgvector()
    await create_chat_history_table()

    
app.include_router(chat.chat_router)

