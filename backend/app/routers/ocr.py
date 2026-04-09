import io
import secrets

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db
from app.models.schemas import OCRResponse, QueryRequest
from app.routers.query import ask_question

router = APIRouter(prefix="/ocr", tags=["ocr"])


async def _extract_text_from_image(image_bytes: bytes) -> str:
    try:
        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(image)
        return text.strip()
    except ImportError:
        raise HTTPException(
            status_code=501,
            detail="OCR dependencies (pytesseract, Pillow) not installed.",
        )


@router.post("/card", response_model=OCRResponse)
async def ocr_card_lookup(
    image: UploadFile = File(...),
    session_token: str | None = Form(None),
    version_id: int | None = Form(None),
    game_id: int | None = Form(None),
    db: AsyncSession = Depends(get_db),
):
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image.")

    image_bytes = await image.read()
    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large (max 10MB).")

    extracted_text = await _extract_text_from_image(image_bytes)
    if not extracted_text:
        raise HTTPException(status_code=422, detail="Could not extract text from image.")

    question = f"What are the rules related to: {extracted_text}"
    req = QueryRequest(
        question=question,
        session_token=session_token or secrets.token_urlsafe(32),
        version_id=version_id,
        game_id=game_id,
    )
    query_response = await ask_question(req, db=db)

    return OCRResponse(extracted_text=extracted_text, query_response=query_response)
