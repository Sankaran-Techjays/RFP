import os
from uuid import uuid4
from fastapi import UploadFile, HTTPException, status
from app.config import get_settings

settings = get_settings()

ALLOWED_MIME_TYPES = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/msword": ".doc"
}


def validate_file(file: UploadFile) -> str:
    """Validate file type and size. Returns detected MIME type."""
    # Check file size
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)

    max_size = settings.max_file_size_mb * 1024 * 1024
    if size > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds {settings.max_file_size_mb}MB limit"
        )

    # Check file extension
    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()

    mime_type = None
    for mt, extension in ALLOWED_MIME_TYPES.items():
        if ext == extension:
            mime_type = mt
            break

    if mime_type is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_FILE_TYPE",
                "message": "Only PDF and Word documents are supported",
                "received": ext,
                "accepted": list(ALLOWED_MIME_TYPES.values())
            }
        )

    return mime_type


def save_upload(file: UploadFile, user_id: str) -> str:
    """Save uploaded file and return the path."""
    mime_type = validate_file(file)
    extension = ALLOWED_MIME_TYPES[mime_type]

    # Create user-specific directory
    user_dir = os.path.join(settings.upload_dir, str(user_id))
    os.makedirs(user_dir, exist_ok=True)

    # Generate unique filename
    filename = f"{uuid4()}{extension}"
    filepath = os.path.join(user_dir, filename)

    # Save file
    with open(filepath, "wb") as f:
        content = file.file.read()
        f.write(content)

    return filepath
