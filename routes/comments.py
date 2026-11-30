from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from models import Comment, Photo, User, UserRole
from sqlalchemy import select
from schemas import CommentCreate, CommentUpdate, CommentResponse
from routes.auth import get_current_user


router = APIRouter(prefix="/photos/{photo_id}/comments", tags=["comments"])


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=CommentResponse)
async def create_comment(photo_id: int, payload: CommentCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Photo).where(Photo.id == photo_id))
    photo = result.scalar_one_or_none()
    if not photo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found.")
    comment = Comment(text=payload.text, photo_id=photo_id, user_id=current_user.id)
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return comment


@router.get("/", response_model=list[CommentResponse])
async def list_comments(photo_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Comment).where(Comment.photo_id == photo_id))
    return result.scalars().all()
    


@router.patch("/{comment_id}", response_model=CommentResponse)
async def update_comment(photo_id: int, payload: CommentUpdate, comment_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Comment).where(Comment.id == comment_id, Comment.photo_id == photo_id))
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found.")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions.")
    
    comment.text = payload.text
    await db.commit()
    await db.refresh(comment)
    return comment

@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(photo_id: int, comment_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Comment).where(Comment.id == comment_id, Comment.photo_id == photo_id))
    comment = result.scalar_one_or_none()
    
    if not comment:
        raise HTTPException(status_code=404, detail="This comment doesn't exist.")
    
    allowed_roles = {UserRole.admin, UserRole.moderator}
    if current_user.role not in allowed_roles:
        raise HTTPException(status_code=403, detail="You don't have permission to do this action.")
    
    await db.delete(comment)
    await db.commit()