from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from app.modules.auth.schemas import UserCreate, UserResponse, Token
from app.core.nats_client import nats_client
from app.core.events import AuthEvents

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(user: UserCreate):
    """
    Signup via NATS
    HTTP → NATS → Auth Handler → Response
    """
    try:
        response = await nats_client.request(AuthEvents.SIGNUP, {
            "username": user.username,
            "email": user.email,
            "password": user.password
        })
        
        if "error" in response:
            raise HTTPException(status_code=400, detail=response["error"])
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Login via NATS
    HTTP → NATS → Auth Handler → Response
    """
    try:
        response = await nats_client.request(AuthEvents.LOGIN, {
            "username": form_data.username,
            "password": form_data.password
        })
        
        if "error" in response:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=response["error"]
            )
        
        return response
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )

@router.get("/me", response_model=UserResponse)
async def get_me(token: str = Depends(OAuth2PasswordBearer(tokenUrl="auth/login"))):
    """
    Get current user via NATS
    """
    try:
        response = await nats_client.request(AuthEvents.VERIFY_TOKEN, {
            "token": token
        })
        
        if "error" in response:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=response["error"]
            )
        
        return response
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )