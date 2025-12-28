"""
RAG Service - Truth-Anchor Retrieval Augmented Generation
The core pipeline that retrieves relevant documents and generates verified answers.
"""

import time
import logging
from typing import Optional

from ..config import settings
from ..models.schemas import (
    QueryRequest,
    QueryResponse,
    SourceDocument,
    LanguageEnum
)
from .embedding_service import EmbeddingService
from .llm_service import LLMService
from .verifier_service import VerifierService

logger = logging.getLogger(__name__)


class RAGService:
    """
    Truth-Anchor RAG Pipeline.
    
    This service:
    1. Retrieves relevant policy documents for a query
    2. Generates an answer grounded in the retrieved context
    3. Verifies the answer against source documents
    4. Returns the answer with verification status and sources
    """
    
    def __init__(self):
        self.embedder = EmbeddingService()
        self.llm = LLMService()
        self.verifier = VerifierService()
    
    async def generate_answer(
        self,
        request: QueryRequest,
        skip_verification: bool = False
    ) -> QueryResponse:
        """
        Generate a verified answer for a user query.
        
        Args:
            request: QueryRequest with question and language
            skip_verification: If True, skip the verification step
            
        Returns:
            QueryResponse with answer, sources, and verification
        """
        start_time = time.time()
        
        # Multilingual Keyword Intent Filtering
        schemes_data = self.embedder.documents
        target_schemes = []
        lower_query = request.question.lower()
        
        # Mapping of common Telugu names to IDs for better filtering
        telugu_map = {
            "అమ్మ ఒడి": "amma_vodi",
            "రైతు భరోసా": "rythu_bharosa",
            "పెన్షన్": "pension_kanuka",
            "ఆరోగ్యశ్రీ": "aarogyasri",
            "విద్యా దీవెన": "vidya_deevena",
            "వసతి దీవెన": "vasathi_deevena"
        }
        
        for te_name, s_id in telugu_map.items():
            if te_name in lower_query:
                target_schemes.append(s_id)
        
        # Also check English IDs
        unique_schemes = list(set([doc['metadata'].get('id') or doc['metadata'].get('scheme_id') for doc in schemes_data if doc.get('metadata')]))
        for s_id in unique_schemes:
            if s_id and s_id.replace('_', ' ') in lower_query:
                target_schemes.append(s_id)
        
        logger.info(f"Searching for: {request.question[:50]}... (Target Filtering: {target_schemes if target_schemes else 'All'})")
        
        # Search for a larger pool of candidates to allow for filtering
        retrieved = self.embedder.search(request.question, top_k=20)
        
        # Build sources list with STRICT filtering
        sources = []
        context_parts = []
        
        if retrieved["documents"][0]:
            candidates_added = 0
            for i, (doc_id, doc_text, metadata, distance) in enumerate(zip(
                retrieved["ids"][0],
                retrieved["documents"][0],
                retrieved["metadatas"][0],
                retrieved["distances"][0]
            )):
                # Logic: If we have target_schemes, ONLY allow documents from those schemes.
                # If we don't have target_schemes, allow the top semantic matches.
                current_scheme_id = metadata.get("scheme_id") or metadata.get("id", "").split("_")[0]
                
                if target_schemes and current_scheme_id not in target_schemes:
                    continue # Skip unrelated schemes if the user asked for a specific one
                
                # Convert distance to confidence
                confidence = max(0, 1 - distance)
                scheme_label = metadata.get("scheme_name") or current_scheme_id or "Unknown Scheme"
                
                sources.append(SourceDocument(
                    id=doc_id,
                    text=doc_text[:300] + "..." if len(doc_text) > 300 else doc_text,
                    scheme_name=scheme_label,
                    clause_id=metadata.get("clause_id"),
                    confidence=confidence
                ))
                
                context_parts.append(f"[Source {len(sources)}] (Scheme: {scheme_label}): {doc_text}")
                candidates_added += 1
                
                # Keep only top 5 sources to avoid prompt bloat
                if candidates_added >= 5:
                    break
        
        # Fallback: if filtering was too strict and we have nothing, retry without filters
        if not sources and target_schemes:
            logger.warning("Target filtering returned no results. Falling back to generic search.")
            # ... reuse the first few items from retrieved ...
            for i in range(min(5, len(retrieved["documents"][0]))):
                doc_text = retrieved["documents"][0][i]
                metadata = retrieved["metadatas"][0][i]
                scheme_label = metadata.get("scheme_name") or "Unknown"
                sources.append(SourceDocument(
                    id=retrieved["ids"][0][i],
                    text=doc_text[:300],
                    scheme_name=scheme_label,
                    confidence=max(0, 1 - retrieved["distances"][0][i])
                ))
                context_parts.append(f"[Source {i+1}] (Scheme: {scheme_label}): {doc_text}")

        context = "\n\n".join(context_parts) if context_parts else "No relevant information found."
        
        # Step 2: Generate answer with LLM
        lang_code = "te" if request.language == LanguageEnum.TELUGU else "en"
        system_prompt, user_prompt = self.llm.build_rag_prompts(request.question, context, lang=lang_code)
        
        try:
            answer = await self.llm.generate(user_prompt, system_prompt=system_prompt)
        except Exception as e:
            # Fallback response when LLM is not available or errors
            logger.error(f"LLM generation failed: {str(e)}")
            if request.language == LanguageEnum.TELUGU:
                answer = f"క్షమించండి, AI సమాధానాన్ని రూపొందించలేకపోయింది. (Error: {str(e)})"
            else:
                answer = f"Sorry, the AI could not generate an answer. (Error: {str(e)})"
        
        # Step 3: Verify the answer
        if skip_verification or not sources:
            from ..models.schemas import VerificationResult
            verification = VerificationResult(
                overall_score=0.0,
                is_safe=False,
                claims=[],
                summary="Verification skipped or no sources available"
            )
        else:
            source_texts = [s.text for s in sources]
            verification = self.verifier.verify_answer(answer, source_texts)
        
        # Calculate response time
        response_time_ms = (time.time() - start_time) * 1000
        
        return QueryResponse(
            query=request.question,
            answer=answer,
            language=request.language,
            sources=sources,
            verification=verification,
            response_time_ms=response_time_ms
        )
    
    async def check_services_health(self) -> dict:
        """Check the health of all dependent services."""
        llm_healthy = await self.llm.check_health()
        embedder_stats = self.embedder.get_collection_stats()
        
        return {
            "llm": {
                "status": "healthy" if llm_healthy else "unhealthy",
                "model": self.llm.model
            },
            "vector_db": {
                "status": "healthy",
                "documents": embedder_stats["total_documents"]
            },
            "verifier": {
                "status": "healthy",
                "model": settings.VERIFIER_MODEL
            }
        }
