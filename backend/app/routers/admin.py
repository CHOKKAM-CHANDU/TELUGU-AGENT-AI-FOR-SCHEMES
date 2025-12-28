"""
Admin Router - Endpoints for managing documents and system administration
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List
import logging
import tempfile
from pathlib import Path

from ..models.schemas import SchemeInfo
from ..services.embedding_service import EmbeddingService
from ..utils.document_loader import DocumentLoader

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["Admin"])

# Initialize services
embedding_service = EmbeddingService()
document_loader = DocumentLoader()


@router.post("/index/all")
async def index_all_documents():
    """
    Index all documents from the data/raw directory.
    This will process all PDFs and JSONs and add them to the vector database.
    """
    try:
        documents = document_loader.load_all_schemes()
        
        if not documents:
            return {
                "status": "warning",
                "message": "No documents found in data/raw directory",
                "indexed": 0
            }
        
        count = embedding_service.add_documents(documents)
        
        return {
            "status": "success",
            "message": f"Successfully indexed {count} documents",
            "indexed": count
        }
        
    except Exception as e:
        logger.error(f"Error indexing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload/pdf")
async def upload_pdf(
    file: UploadFile = File(...),
    scheme_id: str = None
):
    """
    Upload and index a PDF document.
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    try:
        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        # Extract and index
        scheme_data = document_loader.extract_pdf_text(tmp_path)
        
        if scheme_id is None:
            scheme_id = Path(file.filename).stem
        
        documents = document_loader.prepare_documents_for_indexing(scheme_data, scheme_id)
        count = embedding_service.add_documents(documents)
        
        # Clean up
        Path(tmp_path).unlink()
        
        return {
            "status": "success",
            "filename": file.filename,
            "scheme_id": scheme_id,
            "pages_processed": scheme_data["total_pages"],
            "chunks_indexed": count
        }
        
    except Exception as e:
        logger.error(f"Error uploading PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_stats():
    """
    Get statistics about the indexed documents.
    """
    stats = embedding_service.get_collection_stats()
    return stats


@router.get("/list_schemes")
async def list_schemes():
    """
    Get a unique list of all indexed schemes from metadata.
    """
    try:
        # Extract unique scheme names and IDs from documents metadata
        schemes = {}
        for doc in embedding_service.documents:
            metadata = doc.get("metadata", {})
            s_id = metadata.get("scheme_id")
            s_name = metadata.get("scheme_name")
            
            if s_id and s_id not in schemes:
                schemes[s_id] = {
                    "id": s_id,
                    "name": s_name or s_id.replace("_", " ").title()
                }
        
        return list(schemes.values())
    except Exception as e:
        logger.error(f"Error listing schemes: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents")
async def list_documents():
    """
    Get all indexed documents and their metadata.
    """
    try:
        return embedding_service.documents
    except Exception as e:
        logger.error(f"Error retrieving documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/clear")
async def clear_database():
    """
    Clear all documents from the vector database.
    USE WITH CAUTION!
    """
    try:
        embedding_service.clear_collection()
        return {
            "status": "success",
            "message": "Database cleared"
        }
    except Exception as e:
        logger.error(f"Error clearing database: {e}")
        raise HTTPException(status_code=500, detail=str(e))
