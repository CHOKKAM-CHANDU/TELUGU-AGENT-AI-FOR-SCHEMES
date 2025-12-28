"""
Document Loader Utility
Handles loading and processing of government scheme documents.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
import fitz  # PyMuPDF

from ..config import settings

logger = logging.getLogger(__name__)


class DocumentLoader:
    """Utility for loading and processing documents."""
    
    def __init__(self):
        self.raw_dir = settings.RAW_DATA_DIR
        self.processed_dir = settings.PROCESSED_DATA_DIR
    
    def extract_pdf_text(self, pdf_path: str) -> Dict:
        """
        Extract text content from a PDF file.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Dict with filename, total_pages, and pages content
        """
        pdf_path = Path(pdf_path)
        
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        doc = fitz.open(pdf_path)
        
        pages = []
        for page_num, page in enumerate(doc):
            text = page.get_text()
            if text.strip():  # Only add non-empty pages
                pages.append({
                    "page": page_num + 1,
                    "text": text.strip(),
                    "source": str(pdf_path)
                })
        
        doc.close()
        
        return {
            "filename": pdf_path.name,
            "total_pages": len(pages),
            "pages": pages
        }
    
    def chunk_document(
        self,
        text: str,
        chunk_size: int = None,
        overlap: int = None
    ) -> List[str]:
        """
        Split document text into overlapping chunks.
        
        Args:
            text: Full document text
            chunk_size: Number of words per chunk
            overlap: Number of overlapping words
            
        Returns:
            List of text chunks
        """
        if chunk_size is None:
            chunk_size = settings.CHUNK_SIZE
        if overlap is None:
            overlap = settings.CHUNK_OVERLAP
        
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk_words = words[i:i + chunk_size]
            chunk = " ".join(chunk_words)
            if len(chunk.strip()) > 50:  # Minimum chunk size
                chunks.append(chunk)
        
        return chunks
    
    def load_json_scheme(self, json_path: str) -> Dict:
        """
        Load a scheme from JSON format.
        
        Args:
            json_path: Path to JSON file
            
        Returns:
            Parsed scheme data
        """
        json_path = Path(json_path)
        
        if not json_path.exists():
            raise FileNotFoundError(f"JSON not found: {json_path}")
        
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def prepare_documents_for_indexing(
        self,
        scheme_data: any,
        scheme_id: str
    ) -> List[Dict]:
        """
        Prepare documents for vector database indexing.
        Supports single scheme Dict or a List of scheme Dicts.
        """
        # If it's a list (Bulk loading), process recursively
        if isinstance(scheme_data, list):
            all_docs = []
            for item in scheme_data:
                # Use item's specific id if available, else fallback
                item_id = item.get("scheme_id", scheme_id)
                all_docs.extend(self.prepare_documents_for_indexing(item, item_id))
            return all_docs

        documents = []
        
        # If it's PDF-extracted data
        if isinstance(scheme_data, dict) and "pages" in scheme_data:
            # ... existing PDF logic ...
            for page in scheme_data["pages"]:
                chunks = self.chunk_document(page["text"])
                for i, chunk in enumerate(chunks):
                    documents.append({
                        "id": f"{scheme_id}_p{page['page']}_c{i}",
                        "text": chunk,
                        "metadata": {
                            "scheme_id": scheme_id,
                            "page": page["page"],
                            "source": page["source"],
                            "chunk_index": i
                        }
                    })
        
        # If it's structured JSON data
        elif isinstance(scheme_data, dict) and "clauses" in scheme_data:
            scheme_name = scheme_data.get("scheme_name", {})
            
            for clause in scheme_data["clauses"]:
                # Add Telugu version
                if "text_te" in clause:
                    documents.append({
                        "id": f"{scheme_id}_{clause['clause_id']}_te",
                        "text": clause["text_te"],
                        "metadata": {
                            "scheme_id": scheme_id,
                            "scheme_name": scheme_name.get("te", scheme_name.get("en", "")),
                            "clause_id": clause["clause_id"],
                            "language": "te"
                        }
                    })
                
                # Add English version
                if "text_en" in clause:
                    documents.append({
                        "id": f"{scheme_id}_{clause['clause_id']}_en",
                        "text": clause["text_en"],
                        "metadata": {
                            "scheme_id": scheme_id,
                            "scheme_name": scheme_name.get("en", ""),
                            "clause_id": clause["clause_id"],
                            "language": "en"
                        }
                    })
        
        return documents
        
        logger.info(f"Prepared {len(documents)} documents for indexing from {scheme_id}")
        return documents
    
    def load_all_schemes(self) -> List[Dict]:
        """
        Load all scheme documents from the data directory.
        
        Returns:
            List of all prepared documents
        """
        all_documents = []
        
        # Load JSON files
        for json_file in self.raw_dir.glob("*.json"):
            try:
                scheme_data = self.load_json_scheme(json_file)
                scheme_id = json_file.stem
                docs = self.prepare_documents_for_indexing(scheme_data, scheme_id)
                all_documents.extend(docs)
            except Exception as e:
                logger.error(f"Error loading {json_file}: {e}")
        
        # Load PDF files
        for pdf_file in self.raw_dir.glob("*.pdf"):
            try:
                scheme_data = self.extract_pdf_text(pdf_file)
                scheme_id = pdf_file.stem
                docs = self.prepare_documents_for_indexing(scheme_data, scheme_id)
                all_documents.extend(docs)
            except Exception as e:
                logger.error(f"Error loading {pdf_file}: {e}")
        
        logger.info(f"Loaded total of {len(all_documents)} documents from all schemes")
        return all_documents
