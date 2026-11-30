import io
import qrcode
from services.cloudinary_service import upload_and_transform_photo

def generate_qr_code(url: str) -> io.BytesIO:
   qr = qrcode.QRCode(
       version = 1,
       box_size = 10,
       border = 4,
    )
   qr.add_data(url)
   qr.make(fit=True)
   
   image = qr.make_image(fill_color="black", back_color="white")
   buffer = io.BytesIO()
   image.save(buffer, format="PNG")
   buffer.seek(0)
   return buffer

def generate_qr_png(data: str) -> io.BytesIO:
    qr = qrcode.QRCode(
        version=1,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    return buffer