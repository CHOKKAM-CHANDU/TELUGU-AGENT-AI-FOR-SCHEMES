"""
Embedding Service for Vector Database Operations
Uses FAISS for vector storage and semantic search.
"""

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Dict
import logging
import json
from pathlib import Path

from ..config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for embedding documents and semantic search using FAISS."""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self.dimension = self.model.get_sentence_embedding_dimension()
        
        # FAISS index
        self.index = faiss.IndexFlatIP(self.dimension)  # Inner product for cosine similarity
        
        # Document storage
        self.documents: List[Dict] = []
        self.index_path = settings.CHROMA_DB_DIR / "faiss_index.bin"
        self.docs_path = settings.CHROMA_DB_DIR / "documents.json"
        
        # Load existing index if available
        self._load_index()
        
        self._initialized = True
        logger.info(f"EmbeddingService initialized. Index has {self.index.ntotal} documents.")
    
    def _load_index(self):
        """Load index from disk if exists."""
        if self.index_path.exists() and self.docs_path.exists():
            try:
                self.index = faiss.read_index(str(self.index_path))
                with open(self.docs_path, 'r', encoding='utf-8') as f:
                    self.documents = json.load(f)
                logger.info(f"Loaded {len(self.documents)} documents from disk")
            except Exception as e:
                logger.error(f"Error loading index: {e}")
    
    def _save_index(self):
        """Save index to disk."""
        try:
            faiss.write_index(self.index, str(self.index_path))
            with open(self.docs_path, 'w', encoding='utf-8') as f:
                json.dump(self.documents, f, ensure_ascii=False, indent=2)
            logger.info(f"Saved {len(self.documents)} documents to disk")
        except Exception as e:
            logger.error(f"Error saving index: {e}")
    
    def embed_text(self, text: str) -> np.ndarray:
        """Generate normalized embedding for a single text."""
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Generate normalized embeddings for multiple texts."""
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings
    
    def add_documents(self, documents: List[Dict]) -> int:
        """Add documents to the vector database."""
        if not documents:
            return 0
        
        texts = [doc["text"] for doc in documents]
        embeddings = self.embed_texts(texts)
        
        # Add to FAISS index
        self.index.add(embeddings.astype('float32'))
        
        # Store document metadata
        self.documents.extend(documents)
        
        # Save to disk
        self._save_index()
        
        logger.info(f"Added {len(documents)} documents to index")
        return len(documents)
    
    def search(self, query: str, top_k: int = None) -> Dict:
        """Search for relevant documents."""
        if top_k is None:
            top_k = settings.RAG_TOP_K
        
        if self.index.ntotal == 0:
            logger.warning("Index is empty.")
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}
        
        query_embedding = self.embed_text(query).reshape(1, -1).astype('float32')
        
        k = min(top_k, self.index.ntotal)
        distances, indices = self.index.search(query_embedding, k)
        
        # Build results
        ids = []
        docs = []
        metadatas = []
        dists = []
        
        for i, idx in enumerate(indices[0]):
            if idx >= 0 and idx < len(self.documents):
                doc = self.documents[idx]
                ids.append(doc.get("id", str(idx)))
                docs.append(doc.get("text", ""))
                metadatas.append(doc.get("metadata", {}))
                dists.append(float(1 - distances[0][i]))  # Convert similarity to distance
        
        return {
            "ids": [ids],
            "documents": [docs],
            "metadatas": [metadatas],
            "distances": [dists]
        }
    
    def get_collection_stats(self) -> Dict:
        """Get statistics about the index."""
        return {
            "total_documents": self.index.ntotal,
            "dimension": self.dimension
        }
    
    def clear_collection(self):
        """Clear all documents from the index."""
        self.index = faiss.IndexFlatIP(self.dimension)
        self.documents = []
        self._save_index()
        logger.info("Cleared all documents from index")
