import enum
from datetime import datetime
from database import Base
from sqlalchemy import Boolean, DateTime, Enum, Integer, String, func, Text, ForeignKey, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship

photo_m2m_tag = Table(
    "photo_m2m_tag",
    Base.metadata,
    Column("id", Integer, primary_key=True),
    Column("photo_id", Integer, ForeignKey("photos.id", ondelete="CASCADE")),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE")),
)

class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    photos: Mapped[list["Photo"]] = relationship(
        secondary=photo_m2m_tag,
        back_populates="tags",
    )
    
    
class UserRole(str, enum.Enum):
  user = "user"
  moderator = "moderator"
  admin = "admin"

class User(Base):
  __tablename__ = "users"

  id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
  username: Mapped[str] = mapped_column(
      String(50), unique=True, index=True, nullable=False
  )
  email: Mapped[str] = mapped_column(
      String(100), unique=True, index=True, nullable=False
  )
  hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
  created_at: Mapped[datetime] = mapped_column(
      DateTime, server_default=func.now(), nullable=False
  )

  role: Mapped[UserRole] = mapped_column(
      Enum(UserRole), default=UserRole.user, nullable=False
  )

  is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
  comments: Mapped[list["Comment"]] = relationship(back_populates="user", cascade="all, delete-orphan")

class Photo(Base):
    __tablename__ = "photos"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    public_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    transformed_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    owner: Mapped["User"] = relationship(backref="photos")
    tags: Mapped[list["Tag"]] = relationship(
        secondary=photo_m2m_tag,
        back_populates="photos",
        lazy="selectin"
    )
    comments: Mapped[list["Comment"]] = relationship(back_populates="photo", cascade="all, delete-orphan")
class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    photo_id: Mapped[int] = mapped_column(ForeignKey("photos.id", ondelete="CASCADE"), nullable=False)
    user: Mapped["User"] = relationship(back_populates="comments")
    photo: Mapped["Photo"] = relationship(back_populates="comments")