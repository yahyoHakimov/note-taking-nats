from sqlalchemy.orm import Session
from app.core.nats_client import nats_client
from app.core.events import NoteEvents
from app.modules.notes.service import notes_service
from app.modules.notes.schemas import NoteCreate, NoteUpdate
from app.database import SessionLocal
import logging

logger = logging.getLogger(__name__)

async def handle_create_note(data: dict) -> dict:
    """
    Handle create note request via NATS
    
    Request: {"title": "...", "content": "...", "user_id": 1}
    Response: NoteResponse dict
    """
    db = SessionLocal()
    try:
        note_data = NoteCreate(title=data["title"], content=data["content"])
        note = notes_service.create_note(db, note_data, data["user_id"])
        
        # Publish event (async)
        await nats_client.publish(NoteEvents.CREATED, {
            "note_id": note.id,
            "user_id": note.user_id,
            "content": note.content
        })
        
        return {
            "id": note.id,
            "user_id": note.user_id,
            "title": note.title,
            "content": note.content,
            "html_content": note.html_content,
            "file_path": note.file_path,
            "grammar_errors": note.grammar_errors,
            "created_at": note.created_at.isoformat(),
            "updated_at": note.updated_at.isoformat() if note.updated_at else None
        }
    
    except Exception as e:
        logger.error(f"Create note error: {e}")
        raise
    
    finally:
        db.close()

async def handle_get_notes(data: dict) -> dict:
    """
    Handle list notes request via NATS
    
    Request: {"user_id": 1, "search": "optional"}
    Response: {"notes": [...]}
    """
    db = SessionLocal()
    try:
        notes = notes_service.get_notes(
            db, 
            data["user_id"], 
            data.get("search")
        )
        
        return {
            "notes": [
                {
                    "id": n.id,
                    "user_id": n.user_id,  # Add
                    "title": n.title,
                    "content": n.content,
                    "html_content": n.html_content,  # Add
                    "file_path": n.file_path,  # Add
                    "grammar_errors": n.grammar_errors,  # Add
                    "created_at": n.created_at.isoformat(),
                    "updated_at": n.updated_at.isoformat() if n.updated_at else None  # Add
                }
                for n in notes
            ]
        }
    
    except Exception as e:
        logger.error(f"Get notes error: {e}")
        raise
    
    finally:
        db.close()

async def handle_get_note(data: dict) -> dict:
    """Get single note"""
    db = SessionLocal()
    try:
        note = notes_service.get_note(db, data["note_id"], data["user_id"])
        
        return {
            "id": note.id,
            "user_id": note.user_id,
            "title": note.title,
            "content": note.content,
            "html_content": note.html_content,
            "file_path": note.file_path,
            "grammar_errors": note.grammar_errors,
            "created_at": note.created_at.isoformat(),
            "updated_at": note.updated_at.isoformat() if note.updated_at else None
        }
    
    except Exception as e:
        logger.error(f"Get note error: {e}")
        raise
    
    finally:
        db.close()

async def handle_update_note(data: dict) -> dict:
    """Update note"""
    db = SessionLocal()
    try:
        note_data = NoteUpdate(**{k: v for k, v in data.items() if k in ["title", "content"]})
        note = notes_service.update_note(db, data["note_id"], data["user_id"], note_data)
        
        # Publish event
        await nats_client.publish(NoteEvents.UPDATED, {
            "note_id": note.id,
            "user_id": note.user_id
        })
        
        return {
            "id": note.id,
            "title": note.title,
            "content": note.content,
            "html_content": note.html_content,
            "created_at": note.created_at.isoformat(),
            "updated_at": note.updated_at.isoformat() if note.updated_at else None
        }
    
    except Exception as e:
        logger.error(f"Update note error: {e}")
        raise
    
    finally:
        db.close()

async def handle_delete_note(data: dict) -> dict:
    """Delete note"""
    db = SessionLocal()
    try:
        notes_service.delete_note(db, data["note_id"], data["user_id"])
        
        # Publish event
        await nats_client.publish(NoteEvents.DELETED, {
            "note_id": data["note_id"],
            "user_id": data["user_id"]
        })
        
        return {"status": "deleted"}
    
    except Exception as e:
        logger.error(f"Delete note error: {e}")
        raise
    
    finally:
        db.close()

async def register_notes_handlers():
    """Register all notes NATS handlers"""
    await nats_client.subscribe(NoteEvents.CREATE, handle_create_note)
    await nats_client.subscribe(NoteEvents.LIST, handle_get_notes)
    await nats_client.subscribe(NoteEvents.GET, handle_get_note)
    await nats_client.subscribe(NoteEvents.UPDATE, handle_update_note)
    await nats_client.subscribe(NoteEvents.DELETE, handle_delete_note)
    
    logger.info("Notes NATS handlers registered")