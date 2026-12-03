from fastapi import APIRouter, Depends, HTTPException, status, Form, File, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from routes.auth import get_current_user
from crud import prepare_photo_tags
from database import get_db
from models import Photo, Tag, User, UserRole
from schemas import PhotoCreate, PhotoResponse, PhotoTransformRequest, PhotoUpdate
from services.cloudinary_service import build_transformed_photo_url, upload_photo_to_cloudinary
from services.qr_service import generate_qr_code

router = APIRouter(prefix="/photos", tags=["Photos"])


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


@router.get("/{photo_id}", response_model=PhotoResponse)
async def get_photo(
    photo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Photo).where(Photo.id == photo_id))
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found.")
    return photo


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


@router.put("/{photo_id}", response_model=PhotoResponse)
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
    has_staff_access = current_user.role in (UserRole.moderator, UserRole.admin)
    if not (is_owner or has_staff_access):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission.",
        )

    await db.delete(photo)
    await db.commit()
    return None


@router.get("/{photo_id}/qr")
async def get_photo_qr_code(
    photo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Photo).where(Photo.id == photo_id))
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found.")

    target_url = photo.transformed_url or photo.image_url
    buffer = generate_qr_code(target_url)
    return StreamingResponse(buffer, media_type="image/png")


@router.post("/{photo_id}/transform")
async def create_transformed_photo_link(
    photo_id: int,
    payload: PhotoTransformRequest,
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

    if photo.public_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This photo can't be transformed (no Cloudinary public_id).",
        )
        
    target_url = build_transformed_photo_url(
        public_id=photo.public_id,
        width=payload.width,
        height=payload.height,
        crop=payload.crop,
        effect=payload.effect,
    )

    photo.transformed_url = target_url
    await db.commit()
    await db.refresh(photo)

    return {
        "photo_id": photo.id,
        "transformed_url": photo.transformed_url,
    }
    
def _parse_tags(raw_tags: str | None) -> list[str]:
    if not raw_tags:
        return []
    return [tag.strip() for tag in raw_tags.split(",") if tag.strip()][:5]

@router.post("/upload", response_model=PhotoResponse, status_code=status.HTTP_201_CREATED)
async def upload_photo(
    file: UploadFile = File(...),
    description: str = Form(...),
    tags: str | None = Form(default=None, description="Tags, for example: sea, night"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an image.",
        )

    uploaded = await upload_photo_to_cloudinary(file)
    parsed_tags = await prepare_photo_tags(db, _parse_tags(tags))

    new_photo = Photo(
        description=description,
        image_url=uploaded["url"],
        public_id=uploaded["public_id"],
        user_id=current_user.id,
    )
    new_photo.tags = parsed_tags

    db.add(new_photo)
    await db.commit()
    await db.refresh(new_photo)
    return new_photo