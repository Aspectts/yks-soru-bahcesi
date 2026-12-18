"""PDF upload router."""

import os
import uuid
from datetime import datetime
from fastapi import APIRouter, UploadFile, File

router = APIRouter()

UPLOAD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "uploads",
)


@router.post("/api/upload/pdf")
async def upload_pdf(file: UploadFile = File(...)):
    """Upload a PDF file to the uploads/ directory."""
    try:
        os.makedirs(UPLOAD_DIR, exist_ok=True)

        # Generate unique filename
        ext = os.path.splitext(file.filename or "file.pdf")[1]
        unique_name = f"{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(UPLOAD_DIR, unique_name)

        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)

        return {
            "success": True,
            "data": {
                "filename": unique_name,
                "original_name": file.filename,
                "size": len(contents),
                "path": f"/uploads/{unique_name}",
                "uploaded_at": datetime.utcnow().isoformat(),
            },
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
