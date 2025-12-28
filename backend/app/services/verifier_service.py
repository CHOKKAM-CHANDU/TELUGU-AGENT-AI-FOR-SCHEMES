"""
Verifier Service for Hallucination Detection
Uses Natural Language Inference (NLI) to verify AI-generated claims.
"""

import re
import logging
from typing import List, Dict
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from ..config import settings
from ..models.schemas import ClaimVerification, VerificationResult, VerificationLabel

logger = logging.getLogger(__name__)


class VerifierService:
    """Service for verifying AI-generated answers against source documents."""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        """Singleton pattern to avoid loading model multiple times."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        logger.info(f"Loading verifier model: {settings.VERIFIER_MODEL}")
        
        self.tokenizer = AutoTokenizer.from_pretrained(settings.VERIFIER_MODEL)
        self.model = AutoModelForSequenceClassification.from_pretrained(settings.VERIFIER_MODEL)
        
        # Move to GPU if available
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device)
        self.model.eval()
        
        # NLI label mapping (model-specific)
        self.labels = [VerificationLabel.CONTRADICTION, VerificationLabel.ENTAILMENT, VerificationLabel.NEUTRAL]
        
        self._initialized = True
        logger.info(f"VerifierService initialized on {self.device}")
    
    def verify_claim(self, premise: str, hypothesis: str) -> Dict:
        """
        Verify if a hypothesis (claim) is entailed by the premise (source).
        
        Args:
            premise: The source/evidence text
            hypothesis: The claim to verify
            
        Returns:
            Dict with label, confidence, and individual scores
        """
        inputs = self.tokenizer(
            premise,
            hypothesis,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True
        ).to(self.device)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probs = torch.softmax(logits, dim=1)[0]
        
        label_idx = torch.argmax(probs).item()
        
        return {
            "label": self.labels[label_idx],
            "confidence": probs[label_idx].item(),
            "scores": {
                "contradiction": probs[0].item(),
                "entailment": probs[1].item(),
                "neutral": probs[2].item()
            }
        }
    
    def verify_answer(
        self,
        answer: str,
        sources: List[str],
        threshold: float = None
    ) -> VerificationResult:
        """
        Verify an entire answer against source documents.
        
        Args:
            answer: The AI-generated answer
            sources: List of source document texts
            threshold: Minimum score to consider answer safe
            
        Returns:
            VerificationResult with overall score and per-claim details
        """
        if threshold is None:
            threshold = settings.VERIFICATION_THRESHOLD
        
        # Split answer into claims
        claims = self._split_into_claims(answer)
        
        if not claims:
            return VerificationResult(
                overall_score=0.0,
                is_safe=False,
                claims=[],
                summary="No verifiable claims found"
            )
        
        # Combine sources for verification
        combined_source = " ".join(sources)
        
        claim_results = []
        verified_count = 0
        
        for claim in claims:
            verification = self.verify_claim(combined_source, claim)
            
            is_verified = (
                verification["label"] == VerificationLabel.ENTAILMENT and
                verification["confidence"] > settings.CONFIDENCE_THRESHOLD
            )
            
            if is_verified:
                verified_count += 1
            
            claim_results.append(ClaimVerification(
                claim=claim,
                verified=is_verified,
                label=verification["label"],
                confidence=verification["confidence"]
            ))
        
        overall_score = (verified_count / len(claims)) * 100 if claims else 0
        
        return VerificationResult(
            overall_score=overall_score,
            is_safe=overall_score >= (threshold * 100),
            claims=claim_results,
            summary=f"{verified_count}/{len(claims)} claims verified"
        )
    
    def _split_into_claims(self, text: str) -> List[str]:
        """
        Split text into individual verifiable claims.
        
        Handles both English and Telugu sentence boundaries.
        """
        # Telugu uses '।' (purna viram) and standard punctuation
        # Split on periods, question marks, exclamation points, and Telugu purna viram
        sentences = re.split(r'[.!?।]+', text)
        
        # Clean and filter
        claims = []
        for sentence in sentences:
            # Remove source citations like [Source 1]
            clean = re.sub(r'\[Source \d+\]', '', sentence)
            clean = clean.strip()
            
            # Only include substantive claims (more than 10 chars)
            if len(clean) > 10:
                claims.append(clean)
        
        return claims
    
    def get_verification_badge(self, score: float) -> str:
        """Get a visual badge based on verification score."""
        if score >= 90:
            return "✅ Highly Verified"
        elif score >= 70:
            return "✓ Verified"
        elif score >= 50:
            return "⚠️ Partially Verified"
        else:
            return "❌ Unverified"
