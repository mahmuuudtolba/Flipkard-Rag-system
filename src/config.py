import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings , SettingsConfigDict






class Settings(BaseSettings):


    APP_NAME : str
    APP_VERSION : str

    GROQ_API_KEY: str
    HUGGINGFACE_HUB_TOKEN: str


    ASTRA_DB_API_ENDPOINT: str
    ASTRA_DB_APPLICATION_TOKEN: str
    ASTRA_DB_KEYSPACE: str

    EMBEDDING_MODEL: str 
    RAG_MODEL: str 

    model_config = SettingsConfigDict(env_file='.env')



def get_settings() -> Settings:
    return Settings()