from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from routes.photos import get_or_create_tags
MAX_TAGS_PER_PHOTO = 5


async def prepare_photo_tags(db: AsyncSession, tag_names: list[str] | None) -> list:
    if not tag_names:
        return []
    
    if len(tag_names) > MAX_TAGS_PER_PHOTO:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail= "Too many tags")

    return await get_or_create_tags(db, tag_names)