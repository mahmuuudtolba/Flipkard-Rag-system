from psycopg_pool import AsyncConnectionPool
from src.config import get_settings
from src.utils.custom_exception import CustomException
from src.utils.logger import get_logger



logger = get_logger(__name__)
settings = get_settings()

def get_connection_string():
    return f"postgresql+psycopg://{settings.POSTGRES_USER}:{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}"

try:
    logger.info("Connecting to PostgreSQL")
    postgreSQL_pool = AsyncConnectionPool(
        f"dbname={settings.POSTGRES_DB} user={settings.POSTGRES_USER} "
        f"password={settings.POSTGRES_PASSWORD} host={settings.POSTGRES_HOST} "
        f"port={settings.POSTGRES_PORT}",
        min_size=1,
        max_size=20,
        timeout=30,
    )

except Exception as e:
    logger.error("Error while connecting to PostgreSQL")
    raise CustomException("Failed to connect to PostgreSQL", e)

def get_db_connection():
    return postgreSQL_pool.connection()

async def enable_pgvector():
    async with get_db_connection() as conn:
        try:
            logger.info("Enabling pgvector extension")
            async with conn.cursor() as cur:
                await cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        except Exception as e:
            logger.error("Error while enabling pgvector extension")
            raise CustomException("Failed to enable pgvector extension", e)
        


async def create_users_table():
    async with get_db_connection() as conn:
        try:
            logger.info("Creating users table")
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users(
                        id SERIAL PRIMARY KEY,
                        username VARCHAR(255) UNIQUE NOT NULL,
                        email VARCHAR(255) UNIQUE NOT NULL,
                        password_hash VARCHAR(255) NOT NULL,
                        is_active BOOLEAN DEFAULT TRUE,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
        except Exception as e:
            logger.error("Error while creating users table")
            raise CustomException("Failed to create users table", e)

async def create_chat_history_table():
    async with get_db_connection() as conn:
        try:
            logger.info("Creating chat history table")
            async with conn.cursor() as cur:
                # save to chat_history table
                await cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS chat_history(
                        id SERIAL PRIMARY KEY,
                        user_id INTEGER REFERENCES users(id),
                        session_id VARCHAR(255) NOT NULL,
                        role VARCHAR(255) NOT NULL,
                        content TEXT NOT NULL,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
        except Exception as e:
            logger.error("Error while creating chat history table")
            raise CustomException("Failed to create chat history table", e)


