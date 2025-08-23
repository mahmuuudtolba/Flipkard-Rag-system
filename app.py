from fastapi import FastAPI
from src.rag_chain import RAGChainBuilder
from src.data_ingestion import DataIngester
from contextlib import asynccontextmanager
from src.routes import chat





@asynccontextmanager
async def lifespan(app: FastAPI):
    vector_store = DataIngester().ingest(load_existing=True)
    app.state.rag_chain = RAGChainBuilder(vector_store=vector_store)
    yield


app = FastAPI(title="RAG product recommender", lifespan=lifespan)


app.include_router(chat.chat_router)

