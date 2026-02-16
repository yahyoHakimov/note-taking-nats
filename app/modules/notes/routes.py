from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from fastapi.security import OAuth2PasswordBearer
from typing import Optional, List
from app.modules.notes.schemas import NoteCreate, NoteUpdate, NoteResponse, NoteHTML
from app.core.nats_client import nats_client
from app.core.events import AuthEvents, NoteEvents, GrammarEvents  

router = APIRouter(prefix="/notes", tags=["Notes"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """Get current user via NATS"""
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

@router.post("/", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note(
    note: NoteCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create new note via NATS"""
    try:
        response = await nats_client.request(NoteEvents.CREATE, {
            "title": note.title,
            "content": note.content,
            "user_id": current_user["id"]
        })
        
        if "error" in response:
            raise HTTPException(status_code=400, detail=response["error"])
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/upload", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
async def upload_note(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload .md file via NATS"""
    # Validate file extension
    if not file.filename.endswith('.md'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .md files are allowed"
        )
    
    # Read file
    content = await file.read()
    
    try:
        # We'll handle this directly (not via NATS for file upload)
        from app.modules.notes.service import notes_service
        from app.database import SessionLocal
        
        db = SessionLocal()
        note = await notes_service.create_note_from_file(
            db, content, file.filename, current_user["id"]
        )
        db.close()
        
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
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[NoteResponse])
async def get_notes(
    search: Optional[str] = Query(None, description="Search in title and content"),
    current_user: dict = Depends(get_current_user)
):
    """Get all notes via NATS"""
    try:
        response = await nats_client.request(NoteEvents.LIST, {
            "user_id": current_user["id"],
            "search": search
        })
        
        if "error" in response:
            raise HTTPException(status_code=400, detail=response["error"])
        
        return response.get("notes", [])
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{note_id}", response_model=NoteResponse)
async def get_note(
    note_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Get single note via NATS"""
    try:
        response = await nats_client.request(NoteEvents.GET, {
            "note_id": note_id,
            "user_id": current_user["id"]
        })
        
        if "error" in response:
            raise HTTPException(status_code=404, detail=response["error"])
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/{note_id}/html", response_model=NoteHTML)
async def get_note_html(
    note_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Get note rendered as HTML via NATS"""
    try:
        response = await nats_client.request(NoteEvents.GET, {
            "note_id": note_id,
            "user_id": current_user["id"]
        })
        
        if "error" in response:
            raise HTTPException(status_code=404, detail=response["error"])
        
        return {
            "id": response["id"],
            "title": response["title"],
            "html_content": response["html_content"]
        }
    
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/{note_id}", response_model=NoteResponse)
async def update_note(
    note_id: int,
    note_update: NoteUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update note via NATS"""
    try:
        data = {"note_id": note_id, "user_id": current_user["id"]}
        
        if note_update.title:
            data["title"] = note_update.title
        if note_update.content:
            data["content"] = note_update.content
        
        response = await nats_client.request(NoteEvents.UPDATE, data)
        
        if "error" in response:
            raise HTTPException(status_code=404, detail=response["error"])
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

# ========== CHECK GRAMMAR ==========

@router.post("/{note_id}/grammar")
async def check_note_grammar(
    note_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    Check grammar of note content via NATS
    """
    try:
        # Get note first
        note_response = await nats_client.request(NoteEvents.GET, {
            "note_id": note_id,
            "user_id": current_user["id"]
        })
        
        if "error" in note_response:
            raise HTTPException(status_code=404, detail=note_response["error"])
        
        # Check grammar via NATS
        from app.core.events import GrammarEvents
        
        grammar_result = await nats_client.request(GrammarEvents.CHECK, {
            "text": note_response["content"]
        })
        
        return grammar_result
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Delete note via NATS"""
    try:
        response = await nats_client.request(NoteEvents.DELETE, {
            "note_id": note_id,
            "user_id": current_user["id"]
        })
        
        if "error" in response:
            raise HTTPException(status_code=404, detail=response["error"])
        
        return None
    
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))