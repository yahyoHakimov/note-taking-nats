from app.core.nats_client import nats_client
from app.core.events import GrammarEvents, NoteEvents
from app.modules.grammar.service import grammar_service
from app.database import SessionLocal
from app.models import Note
import json
import logging

logger = logging.getLogger(__name__)

async def handle_grammar_check(data: dict) -> dict:
    """
    Handle grammar check request via NATS
    
    Request: {"text": "..."}
    Response: {"errors_count": 2, "errors": [...]}
    """
    try:
        result = await grammar_service.check_grammar(data["text"])
        return result
    
    except Exception as e:
        logger.error(f"Grammar check error: {e}")
        return {"errors_count": 0, "errors": [], "error": str(e)}

async def on_note_created(data: dict):
    """
    Event listener: When note is created, check grammar automatically
    
    This is async/background processing - doesn't block note creation
    """
    try:
        logger.info(f"📝 Grammar: Auto-checking note {data['note_id']}")
        
        # Check grammar
        result = await grammar_service.check_grammar(data["content"])
        
        # Save to database
        db = SessionLocal()
        note = db.query(Note).filter(Note.id == data["note_id"]).first()
        
        if note:
            note.grammar_errors = json.dumps(result)
            db.commit()
            logger.info(f"✅ Grammar: Saved {result['errors_count']} errors for note {data['note_id']}")
        
        db.close()
        
        # Publish event
        await nats_client.publish(GrammarEvents.CHECKED, {
            "note_id": data["note_id"],
            "errors_count": result["errors_count"]
        })
    
    except Exception as e:
        logger.error(f"Auto grammar check failed: {e}")

async def register_grammar_handlers():
    """Register all grammar NATS handlers"""
    # Request-reply handler
    await nats_client.subscribe(GrammarEvents.CHECK, handle_grammar_check)
    
    # Event listener (pub-sub)
    await nats_client.subscribe(NoteEvents.CREATED, on_note_created)
    
    logger.info("Grammar NATS handlers registered")