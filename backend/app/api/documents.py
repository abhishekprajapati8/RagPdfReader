import os
import uuid

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.db import SessionLocal, init_db
from app.models.document import Document
from app.services.pdf_service import extract_pages
from app.services.vector_service import index_document

router = APIRouter()
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./data/uploads")

init_db()   # creates the "documents" table on startup if it is missing


@router.post("/documents/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    os.makedirs(UPLOAD_DIR, exist_ok=True)

    document_id = str(uuid.uuid4())
    path = os.path.join(UPLOAD_DIR, f"{document_id}.pdf")

    content = await file.read()
    with open(path, "wb") as output:
        output.write(content)

    pages = extract_pages(path)
    chunk_count = index_document(document_id, file.filename, pages)

    with SessionLocal() as db:
        doc = Document(
            id=document_id,
            filename=file.filename,
            pages=len(pages),
            chunks=chunk_count,
        )
        db.add(doc)
        db.commit()
        data = doc.to_dict()

    return {
        "success": True,
        "message": "PDF uploaded and indexed",
        "data": data,
    }


@router.get("/documents")
def list_documents():
    with SessionLocal() as db:
        docs = db.query(Document).order_by(Document.created_at).all()
        return {"success": True, "data": [d.to_dict() for d in docs]}