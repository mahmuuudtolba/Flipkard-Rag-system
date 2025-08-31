from fastapi import FastAPI
from src.rag_chain import RAGChainBuilder
from src.data_ingestion import DataIngester
from contextlib import asynccontextmanager
from src.routes import chat, auth
from src.database import enable_pgvector, create_chat_history_table, create_users_table





@asynccontextmanager
async def lifespan(app: FastAPI):




    vector_store = DataIngester().ingest(load_existing=False)
    app.state.rag_chain = RAGChainBuilder(vector_store=vector_store)

    await enable_pgvector()
    await create_users_table()
    await create_chat_history_table()


    yield


app = FastAPI(title="RAG product recommender", lifespan=lifespan)

    
app.include_router(chat.chat_router)
app.include_router(auth.auth_router)

