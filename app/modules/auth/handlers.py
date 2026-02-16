from sqlalchemy.orm import Session
from app.core.nats_client import nats_client
from app.core.events import AuthEvents
from app.modules.auth.service import auth_service
from app.database import SessionLocal
import logging

logger = logging.getLogger(__name__)

async def handle_signup(data: dict) -> dict:
    """
    Handle signup request via NATS
    
    Request: {"username": "alice", "email": "alice@test.com", "password": "pass123"}
    Response: {"id": 1, "username": "alice", "email": "alice@test.com", "created_at": "..."}
    """
    db = SessionLocal()
    try:
        user = auth_service.signup(
            db=db,
            username=data["username"],
            email=data["email"],
            password=data["password"]
        )
        
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "created_at": user.created_at.isoformat()
        }
    
    except Exception as e:
        logger.error(f"Signup error: {e}")
        raise
    
    finally:
        db.close()

async def handle_login(data: dict) -> dict:
    """
    Handle login request via NATS
    
    Request: {"username": "alice", "password": "pass123"}
    Response: {"access_token": "...", "token_type": "bearer"}
    """
    db = SessionLocal()
    try:
        result = auth_service.login(
            db=db,
            username=data["username"],
            password=data["password"]
        )
        
        return result
    
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise
    
    finally:
        db.close()

async def handle_verify_token(data: dict) -> dict:
    """
    Handle token verification via NATS
    
    Request: {"token": "eyJhbGci..."}
    Response: {"username": "alice"} or {"error": "Invalid token"}
    """
    db = SessionLocal()
    try:
        token_data = auth_service.verify_token(data["token"])
        user = auth_service.get_user_by_username(db, token_data.username)
        
        if not user:
            return {"error": "User not found"}
        
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "created_at": user.created_at.isoformat()
        }
    
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        return {"error": str(e)}
    
    finally:
        db.close()

async def register_auth_handlers():
    """Register all auth NATS    handlers"""
    await nats_client.subscribe(AuthEvents.SIGNUP, handle_signup)
    await nats_client.subscribe(AuthEvents.LOGIN, handle_login)
    await nats_client.subscribe(AuthEvents.VERIFY_TOKEN, handle_verify_token)
    
    logger.info("Auth NATS handlers registered")