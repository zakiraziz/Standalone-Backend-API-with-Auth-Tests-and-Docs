import logging
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from z2.auth import get_current_user
from z2.database import get_db_session
from z2.models.note import Note
from z2.models.user import User
from z2.validation.schemas import NoteCreate, NoteResponse, NoteUpdate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notes", tags=["Notes"])


def _parse_note_id(note_id: str) -> UUID:
    try:
        return UUID(note_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid note id") from exc


@router.post(
    "/",
    response_model=NoteResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Note created successfully"},
        401: {"description": "Not authenticated"},
        413: {"description": "Request body too large"},
        422: {"description": "Validation error"},
    },
    summary="Create a new note",
    description="Creates a new note for the authenticated user. Requires a valid JWT bearer token.",
)
def create_note(
    note_data: NoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    note = Note(title=note_data.title, content=note_data.content, owner_id=current_user.id)
    try:
        db.add(note)
        db.commit()
        db.refresh(note)
    except Exception:
        db.rollback()
        logger.exception("Failed to create note for user %s", current_user.id)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create note")
    return note


@router.get(
    "/",
    response_model=list[NoteResponse],
    responses={
        200: {"description": "List of notes for the authenticated user"},
        401: {"description": "Not authenticated"},
        422: {"description": "Validation error - invalid pagination parameters"},
    },
    summary="List all user notes",
    description="Returns a paginated list of notes belonging to the authenticated user. "
    "Pagination is controlled via skip (offset) and limit (max 100 per page).",
)
def list_notes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=100, description="Maximum records per page (1-100)"),
):
    notes = (
        db.query(Note)
        .filter(Note.owner_id == current_user.id)
        .order_by(Note.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return notes


@router.get(
    "/{note_id}",
    response_model=NoteResponse,
    responses={
        200: {"description": "Note details"},
        400: {"description": "Invalid note UUID format"},
        401: {"description": "Not authenticated"},
        404: {"description": "Note not found"},
    },
    summary="Get a single note",
    description="Retrieves a specific note by its UUID. Only returns notes owned by the authenticated user.",
)
def get_note(
    note_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    note_uuid = _parse_note_id(note_id)
    note = db.query(Note).filter(Note.id == note_uuid, Note.owner_id == current_user.id).first()
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    return note


@router.put(
    "/{note_id}",
    response_model=NoteResponse,
    responses={
        200: {"description": "Updated note"},
        400: {"description": "Invalid note UUID format"},
        401: {"description": "Not authenticated"},
        404: {"description": "Note not found"},
        413: {"description": "Request body too large"},
        422: {"description": "Validation error"},
    },
    summary="Update a note",
    description="Updates a specific note. Only partial updates are supported (title and/or content). "
    "Only updates notes owned by the authenticated user.",
)
def update_note(
    note_id: str,
    note_data: NoteUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    note_uuid = _parse_note_id(note_id)

    note = db.query(Note).filter(Note.id == note_uuid, Note.owner_id == current_user.id).first()
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")

    update_data = note_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No fields to update")

    for field, value in update_data.items():
        setattr(note, field, value)
    note.updated_at = datetime.now(timezone.utc)
    try:
        db.commit()
        db.refresh(note)
    except Exception:
        db.rollback()
        logger.exception("Failed to update note %s", note_uuid)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to update note")
    return note


@router.delete(
    "/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        204: {"description": "Note deleted successfully"},
        400: {"description": "Invalid note UUID format"},
        401: {"description": "Not authenticated"},
        404: {"description": "Note not found"},
    },
    summary="Delete a note",
    description="Deletes a specific note. Only deletes notes owned by the authenticated user.",
)
def delete_note(
    note_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    note_uuid = _parse_note_id(note_id)

    note = db.query(Note).filter(Note.id == note_uuid, Note.owner_id == current_user.id).first()
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    try:
        db.delete(note)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Failed to delete note %s", note_uuid)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to delete note")