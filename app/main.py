from dotenv import load_dotenv

load_dotenv()

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app import models
from app.database import Base, engine, get_db
from app.models import DocumentType
from app.schemas import DocumentOut, PriceListItemOut, QuoteLineItemOut, UploadResult
from app.services.extraction_service import process_upload
from app.services.file_parser import detect_format

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Data Extraction", version="0.1.0")

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents/upload", response_model=UploadResult)
async def upload_document(
    document_type: DocumentType = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        detect_format(file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 10MB limit")

    document = process_upload(db, file.filename, content, document_type)

    price_items = db.query(models.PriceListItem).filter_by(document_id=document.id).all()
    quote_items = db.query(models.QuoteLineItem).filter_by(document_id=document.id).all()

    return UploadResult(
        document=DocumentOut.model_validate(document),
        price_items=[PriceListItemOut.model_validate(i) for i in price_items],
        quote_items=[QuoteLineItemOut.model_validate(i) for i in quote_items],
    )


@app.get("/documents", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    return db.query(models.Document).order_by(models.Document.created_at.desc()).all()


@app.get("/documents/{document_id}/price-items", response_model=list[PriceListItemOut])
def get_price_items(document_id: int, db: Session = Depends(get_db)):
    return db.query(models.PriceListItem).filter_by(document_id=document_id).all()


@app.get("/documents/{document_id}/quote-items", response_model=list[QuoteLineItemOut])
def get_quote_items(document_id: int, db: Session = Depends(get_db)):
    return db.query(models.QuoteLineItem).filter_by(document_id=document_id).all()
