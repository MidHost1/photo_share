from fastapi import FastAPI
from routes import auth, photos, comments, users

app = FastAPI(title="PhotoShare API", description="API for PhotoShare application", version="1.0.0")

app.include_router(auth.router)
app.include_router(photos.router)
app.include_router(comments.router)
app.include_router(users.router)

@app.get("/")
async def root():
    return {"message": "PhotoShare API is running. Visit /docs for API documentation."}
