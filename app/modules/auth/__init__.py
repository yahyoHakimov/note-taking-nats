from app.modules.auth.routes import router
from app.modules.auth.handlers import register_auth_handlers

__all__ = ["router", "register_auth_handlers"]