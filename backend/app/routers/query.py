"""
Query Router - Main API endpoints for querying TeluGuard
"""

from fastapi import APIRouter, HTTPException
import logging

from ..models.schemas import QueryRequest, QueryResponse
from ..services.rag_service import RAGService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Query"])

# Initialize RAG service
rag_service = RAGService()


@router.post("/query", response_model=QueryResponse)
async def query_teluguard(request: QueryRequest):
    """
    Query TeluGuard for information about government schemes.
    
    The system will:
    1. Search for relevant policy documents
    2. Generate an answer grounded in official sources
    3. Verify the answer for accuracy
    4. Return the answer with sources and verification status
    """
    try:
        response = await rag_service.generate_answer(request)
        
        # Log verification status
        if response.verification.is_safe:
            logger.info(f"Query answered with {response.verification.overall_score:.1f}% confidence")
        else:
            logger.warning(f"Low confidence answer: {response.verification.overall_score:.1f}%")
        
        return response
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Internal Server Error: {str(e)}"
        )


@router.post("/query/simple")
async def simple_query(request: QueryRequest):
    """
    Simple query endpoint that skips verification.
    Useful for testing and faster responses.
    """
    try:
        response = await rag_service.generate_answer(request, skip_verification=True)
        return response
    except Exception as e:
        logger.error(f"Error processing simple query: {e}")
        raise HTTPException(status_code=500, detail=str(e))
