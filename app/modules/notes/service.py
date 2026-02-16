from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import List, Optional
from pathlib import Path
import uuid

from app.models import Note
from app.modules.notes.schemas import NoteCreate, NoteUpdate
from app.modules.notes.markdown_processor import markdown_to_html, extract_title_from_markdown

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

class NotesService:
    """Notes business logic"""
    
    @staticmethod
    def create_note(db: Session, note_data: NoteCreate, user_id: int) -> Note:
        """Create new note"""
        # Render markdown to HTML
        html_content = markdown_to_html(note_data.content)
        
        # Create note
        new_note = Note(
            title=note_data.title,
            content=note_data.content,
            html_content=html_content,
            user_id=user_id
        )
        
        db.add(new_note)
        db.commit()
        db.refresh(new_note)
        
        return new_note
    
    @staticmethod
    def get_notes(
        db: Session, 
        user_id: int, 
        search: Optional[str] = None
    ) -> List[Note]:
        """Get all notes for user with optional search"""
        query = db.query(Note).filter(Note.user_id == user_id)
        
        # Search filter
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                (Note.title.ilike(search_filter)) |
                (Note.content.ilike(search_filter))
            )
        
        # Order by newest first
        notes = query.order_by(Note.created_at.desc()).all()
        
        return notes
    
    @staticmethod
    def get_note(db: Session, note_id: int, user_id: int) -> Note:
        """Get single note"""
        note = db.query(Note).filter(
            Note.id == note_id,
            Note.user_id == user_id
        ).first()
        
        if not note:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Note not found"
            )
        
        return note
    
    @staticmethod
    def update_note(
        db: Session, 
        note_id: int, 
        user_id: int, 
        note_data: NoteUpdate
    ) -> Note:
        """Update note"""
        note = NotesService.get_note(db, note_id, user_id)
        
        # Update fields
        update_data = note_data.model_dump(exclude_unset=True)
        
        for key, value in update_data.items():
            setattr(note, key, value)
        
        # Re-render if content changed
        if 'content' in update_data:
            note.html_content = markdown_to_html(note.content)
        
        db.commit()
        db.refresh(note)
        
        return note
    
    @staticmethod
    def delete_note(db: Session, note_id: int, user_id: int):
        """Delete note"""
        note = NotesService.get_note(db, note_id, user_id)
        
        # Delete file if exists
        if note.file_path:
            file_path = Path(note.file_path)
            if file_path.exists():
                file_path.unlink()
        
        db.delete(note)
        db.commit()
    
    @staticmethod
    async def create_note_from_file(
        db: Session, 
        file_content: bytes, 
        filename: str, 
        user_id: int
    ) -> Note:
        """Create note from uploaded file"""
        # Decode content
        md_content = file_content.decode('utf-8')
        
        # Generate unique filename
        unique_filename = f"{uuid.uuid4()}.md"
        file_path = UPLOAD_DIR / unique_filename
        
        # Save file
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        # Extract title
        title = extract_title_from_markdown(md_content)
        
        # Render to HTML
        html_content = markdown_to_html(md_content)
        
        # Create note
        new_note = Note(
            title=title,
            content=md_content,
            html_content=html_content,
            file_path=str(file_path),
            user_id=user_id
        )
        
        db.add(new_note)
        db.commit()
        db.refresh(new_note)
        
        return new_note

notes_service = NotesService()