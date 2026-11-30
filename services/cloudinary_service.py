import os
from dotenv import load_dotenv
import cloudinary
import cloudinary.uploader
from cloudinary import CloudinaryImage
from fastapi import UploadFile
from cloudinary.utils import cloudinary_url


load_dotenv()


cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True,
)


def upload_and_transform_photo(file_obj, folder: str = "photoshare") -> tuple[str, str]:
    upload_result = cloudinary.uploader.upload(
        file_obj,
        folder=folder,
        resource_type="image",
    )

    public_id: str = upload_result["public_id"]

    transformed_url: str = CloudinaryImage(public_id).build_url(
        width=800,
        height=600,
        crop="limit",
        quality="auto",
        fetch_format="auto",
    )

    return public_id, transformed_url


def init_cloudinary(cloud_name: str, api_key: str, api_secret: str) -> None:
    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True,
    )


async def upload_photo_to_cloudinary(file: UploadFile, folder: str = "photoshare") -> dict[str, str]:
    content = await file.read()
    result = cloudinary.uploader.upload(content, folder=folder)
    return {"public_id": result["public_id"], "url": result["secure_url"]}

def build_transformed_photo_url(
    public_id: str,
    width: int | None = None,
    height: int | None = None,
    crop: str = "fill",
    effect: str | None = None,
) -> str:
    transformation: dict[str, int | str] = {}

    if width is not None:
        transformation["width"] = width
    if height is not None:
        transformation["height"] = height
    if crop and (width is not None or height is not None):
        transformation["crop"] = crop
    if effect:
        transformation["effect"] = effect

    url, _ = cloudinary_url(
        public_id,
        transformation=transformation or None,
        secure=True,
    )
    return url