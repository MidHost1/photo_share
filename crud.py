from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Tag

MAX_TAGS_PER_PHOTO = 5


async def get_or_create_tags(db: AsyncSession, tag_names: list[str]) -> list[Tag]:
    normalized_names = {
        name.strip().lower()
        for name in tag_names
        if name and name.strip()
    }
    if len(normalized_names) > MAX_TAGS_PER_PHOTO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {MAX_TAGS_PER_PHOTO} tags allowed",
        )

    tags: list[Tag] = []
    for name in normalized_names:
        result = await db.execute(select(Tag).where(Tag.name == name))
        tag = result.scalar_one_or_none()
        if tag is None:
            tag = Tag(name=name)
            db.add(tag)
            await db.flush()
        tags.append(tag)
    return tags


async def prepare_photo_tags(db: AsyncSession, tag_names: list[str] | None) -> list[Tag]:
    if not tag_names:
        return []

    if len(tag_names) > MAX_TAGS_PER_PHOTO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {MAX_TAGS_PER_PHOTO} tags allowed",
        )

    return await get_or_create_tags(db, tag_names)