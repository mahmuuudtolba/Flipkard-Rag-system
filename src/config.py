import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings , SettingsConfigDict






class Settings(BaseSettings):
    GROQ_API_KEY: str
    HUGGINGFACE_HUB_TOKEN: str


    ASTRA_DB_API_ENDPOINT: str
    ASTRA_DB_APPLICATION_TOKEN: str
    ASTRA_DB_KEYSPACE: str

    EMBEDDING_MODEL: str = "BAAI/bge-base-en-v1.5"
    RAG_MODEL: str = "llama-3.1-8b-instant"

    model_config = SettingsConfigDict(env_file='.env')



def get_settings() -> Settings:
    return Settings()