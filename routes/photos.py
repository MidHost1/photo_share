from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from crud import prepare_photo_tags
from database import get_db
from models import Photo, User, UserRole, Tag
from schemas import PhotoResponse, PhotoUpdate, PhotoCreate
from auth import get_current_user


router = APIRouter(prefix="/photos", tags=["Photos"])


@router.get("/", response_model=List[PhotoResponse])
async def get_photos(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Photo).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

@router.patch("/{photo_id}", response_model=PhotoResponse)
async def update_photo(
    photo_id: int,
    body: PhotoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Photo).filter(Photo.id == photo_id)
    result = await db.execute(stmt)
    photo = result.scalars().first()

    if not photo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found")

    if photo.user_id != current_user.id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")

    if body.description is not None:
        photo.description = body.description

    await db.commit()
    await db.refresh(photo)
    return photo

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_photo(
    description: str,
    image_url: str,
    db:AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    new_photo = Photo(description=description, user_id=current_user.id, image_url=image_url)
    db.add(new_photo)
    await db.commit()
    await db.refresh(new_photo)
    return new_photo

@router.get("/{photo_id}")
async def get_photo(
    photo_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Photo).where(Photo.id == photo_id))
    obj = result.scalars().first()
    if obj is None:
        raise HTTPException(status_code=404, detail="Not found")
    return {"photo_id": photo_id}

@router.delete("/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_photo(
    photo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Photo).filter(Photo.id == photo_id))
    photo = result.scalars().first()
    
    if photo is None:
        raise HTTPException(status_code=404, detail="Not found")
    
    if photo.user_id != current_user.id and current_user.role not in (
        UserRole.moderator, 
        UserRole.admin
    ):
        raise HTTPException(status_code=403, detail="You don't have permission")
    
    await db.delete(photo)
    await db.commit()
    return None

async def get_or_create_tags(tag_names: list[str], db: AsyncSession) -> list[Tag]:
    new_tag_names = {
        name.strip().lower() 
        for name in tag_names 
        if name and name.strip()
    }
    if len(new_tag_names) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 tags allowed")
    
    tags = []
    for name in new_tag_names:
        result = await db.execute(select(Tag).filter(Tag.name == name))
        tag = result.scalars().first()
        if tag is None:
            tag = Tag(name=name) 
            db.add(tag)
            await db.flush()
        tags.append(tag)
    return tags

@router.post("/", response_model=PhotoResponse, status_code=status.HTTP_201_CREATED)
async def create_photo(
    body: PhotoCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tags = await prepare_photo_tags(db, body.tags)

    new_photo = Photo(
        description=body.description,
        image_url=body.image_url,
        user_id=current_user.id,
    )
    new_photo.tags = tags

    db.add(new_photo)
    await db.commit()
    await db.refresh(new_photo)
    return new_photo
    
@router.patch("/{photo_id}", response_model=PhotoResponse) # або @router.put("/{photo_id}")
async def update_photo(
    photo_id: int,
    body: PhotoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Photo).where(Photo.id == photo_id))
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found.")

    is_owner = photo.user_id == current_user.id
    is_admin = current_user.role == UserRole.admin
    if not (is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission.",
        )
    if body.description is not None:
        photo.description = body.description

    if body.tags is not None:
        photo.tags = await prepare_photo_tags(db, body.tags)

    await db.commit()
    await db.refresh(photo)
    return photo

@router.delete("/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_photo(
    photo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Photo).where(Photo.id == photo_id))
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found.")

    is_owner = photo.user_id == current_user.id
    is_admin = current_user.role == UserRole.admin
    if not (is_owner or is_admin):
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail="You don't have permission."
        )
    
    await db.delete(photo)
    await db.commit()
    
@router.get("/{photo_id}", response_model=PhotoResponse) # або за унікальним slug/token/link полем з твого Photo
async def get_photo(
    photo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Photo).where(Photo.id == photo_id))
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Photo not found.")
    return photo

@router.get("/", response_model=list[PhotoResponse])
async def list_photos(
    skip: int = 0,
    limit: int = 10,
    tag: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Photo)

    if tag:
        query = query.where(Photo.tags.any(Tag.name == tag))

    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()