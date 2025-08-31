from fastapi import APIRouter , HTTPException , Depends
from fastapi.security import OAuth2PasswordBearer , OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional
from datetime import datetime , timedelta
from jose import JWTError , jwt
from src.auth.user_manager import UserManager
from src.config import get_settings



settings = get_settings()
auth_router = APIRouter(prefix="/auth" , tags=["authentication"])


# JWT Configuration
SECRET_KEY = settings.JWT_SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

class Token(BaseModel):
    access_token: str
    token_type: str

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime  


def create_access_token(data: dict , expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta

    else:
        expire = datetime.utcnow() + timedelta(minutes=60)

    to_encode.update({"exp":expire})
    encoded_jwt = jwt.encode(to_encode , SECRET_KEY , algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str= Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token , SECRET_KEY , algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except:
        raise credentials_exception
    

    user = await UserManager.get_user_by_username(username)
    if user is None:
        raise credentials_exception
    return user
        

@auth_router.post("/register" , response_model=UserResponse)
async def register(user_data : UserCreate):
    existing_user = await UserManager.get_user_by_username(user_data.username)
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username already registered"
        )
    
    return await UserManager.create_user(
        username=user_data.username,
        email=user_data.email,
        password=user_data.password
    )


@auth_router.post("/login" , response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await UserManager.authenticate_user(form_data.username , 
                                               form_data.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@auth_router.get("/me" , response_model=UserResponse)
async def read_users_me(current_user: dict = Depends(get_current_user)):
    return current_user
