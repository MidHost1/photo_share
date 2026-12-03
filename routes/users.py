from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Photo, User, UserRole
from routes.auth import get_current_user
from schemas import UserProfile, UserResponse, UserUpdate 

router = APIRouter(prefix="/users", tags=["Users"])


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="You don't have permission.")
    return current_user


@router.get("/me", response_model=UserResponse)
async def my_account(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/{username}", response_model=UserProfile)
async def find_profile(
    username: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="Not found.")

    photos_count = await db.scalar(
        select(func.count(Photo.id)).where(Photo.user_id == user.id)
    )
    return UserProfile(
        username=user.username,
        created_at=user.created_at,
        photos_count=photos_count,
    )

@router.put("/me", response_model=UserResponse)
async def edit_myself(
    body: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if body.username is not None and body.username != current_user.username:
        taken = await db.scalar(
            select(User.id).where(
                User.username == body.username,
                User.id != current_user.id,
            )
        )
        if taken is not None:
            raise HTTPException(status_code=400, detail="Username is not available.")

    if body.email is not None and body.email != current_user.email:
        taken = await db.scalar(
            select(User.id).where(
                User.email == body.email,
                User.id != current_user.id,
            )
        )
        if taken is not None:
            raise HTTPException(status_code=400, detail="Email is not available.")

    if body.username is not None:
        current_user.username = body.username
    if body.email is not None:
        current_user.email = body.email

    await db.commit()
    await db.refresh(current_user)
    return current_user
        
@router.patch("/{user_id}/ban", response_model=UserResponse)
async def ban_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail ="Administrator can't ban themselves.")

    user.is_active = False
    await db.commit()
    await db.refresh(user)
    return user
        


