from passlib.context import CryptContext
from src.database import get_db_connection
from src.utils.logger import get_logger
from src.utils.custom_exception import CustomException
from typing import Optional , Dict



logger = get_logger(__name__)
pwd_context = CryptContext(schemes=['bcrypt'] , deprecated = 'auto')


class UserManager:
    @staticmethod
    def verify_password(plain_password: str , hashed_password:str) -> bool:
        return pwd_context.verify(plain_password , hashed_password)
    
    @staticmethod
    def get_password_hash(password: str) -> str:
        return pwd_context.hash(password)
    

    @staticmethod
    async def create_user(username: str, email: str, password: str) -> Dict:
        """Create a new user"""
        async with get_db_connection() as conn:
            try:
                logger.info(f"Creating user: {username}")
                hashed_password = UserManager.get_password_hash(password)
                async with conn.cursor() as cur:
                    await cur.execute(
                        """
                        INSERT INTO users (username, email, password_hash)
                        VALUES (%s, %s, %s)
                        RETURNING id, username, email, created_at
                        """,
                        (username, email, hashed_password)
                    )
                    user = await cur.fetchone()
                    await conn.commit()
                    return {
                        "id": user[0],
                        "username": user[1],
                        "email": user[2],
                        "created_at": user[3]
                    }
            except Exception as e:
                logger.error(f"Error creating user: {username}")
                raise CustomException(f"Failed to create user: {username}", e)
    


    @staticmethod
    async def authenticate_user(username:str , password:str ) -> Optional[Dict]:
        async with get_db_connection() as conn:
            try:
                logger.info(f"Authenticating user: {username}")
                async with conn.cursor() as cur:
                    await cur.execute(
                    """
                    SELECT id, username , email , password_hash , is_active
                    FROM users
                    WHERE username = %s
                    """,
                    (username,)
                    )

                    user = await cur.fetchone()

                    if not user:
                        logger.warning(f"User not found: {username}")
                        return None
                    
                    if not UserManager.verify_password(password , user[3]):
                        logger.warning(f"Invalid password for user: {username}")


                    if not user[4]:
                        logger.warning(f"User is not active: {username}")
                        return None
                    
                    return {
                        "id":user[0],
                        "username":user[1],
                        "email":user[2]
                    }
                
            except Exception as e:
                logger.error(f"Error authenticating user: {username}")
                raise CustomException(f"Failed to authenticate user: {username}", e)
            

    @staticmethod
    async def get_user_by_username(username: str) -> Optional[Dict]:
        """Get user info by username"""
        async with get_db_connection() as conn:
            try:
                logger.info(f"Getting user info: {username}")
                async with conn.cursor() as cur:
                    await cur.execute(
                        """
                        SELECT id, username, email, is_active, created_at
                        FROM users
                        WHERE username = %s
                        """,
                        (username,)
                    )
                    user = await cur.fetchone()
                    
                    if not user:
                        return None

                    return {
                        "id": user[0],
                        "username": user[1],
                        "email": user[2],
                        "is_active": user[3],
                        "created_at": user[4]
                    }
            except Exception as e:
                logger.error(f"Error getting user info: {username}")
                raise CustomException(f"Failed to get user info: {username}", e)
        