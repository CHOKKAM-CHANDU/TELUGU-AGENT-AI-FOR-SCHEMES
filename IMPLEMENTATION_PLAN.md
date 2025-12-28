# TeluGuard: Detailed Implementation Plan

## 🎯 Project Overview

**TeluGuard** is a hallucination-resistant AI system that provides verified information about Telugu government schemes to rural citizens.

**Core Components:**
1. Truth-Anchor RAG Pipeline
2. Judge-Verifier Model (Hallucination Detection)
3. Cross-Lingual Fact-Linker
4. TeluBench Evaluation Dataset
5. Voice-Enabled Web Interface

---

## 📁 Project Structure

```
TeluGuard/
├── backend/                    # FastAPI Python Backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI entry point
│   │   ├── config.py          # Configuration settings
│   │   ├── models/
│   │   │   ├── schemas.py     # Pydantic models
│   │   │   └── responses.py   # Response models
│   │   ├── services/
│   │   │   ├── rag_service.py         # RAG pipeline
│   │   │   ├── verifier_service.py    # Hallucination detector
│   │   │   ├── embedding_service.py   # Text embeddings
│   │   │   ├── llm_service.py         # LLM integration
│   │   │   └── cross_lingual.py       # Translation checker
│   │   ├── utils/
│   │   │   ├── document_loader.py     # PDF/JSON parser
│   │   │   └── text_processor.py      # Text cleaning
│   │   └── routers/
│   │       ├── query.py       # Query endpoints
│   │       └── admin.py       # Admin endpoints
│   ├── data/
│   │   ├── raw/               # Original PDFs/JSONs
│   │   ├── processed/         # Cleaned documents
│   │   └── chroma_db/         # Vector database
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                   # Next.js Web App
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   └── lib/
│   ├── public/
│   └── package.json
├── benchmark/                  # TeluBench Dataset
│   ├── telubench_v1.json      # 200+ Q&A pairs
│   ├── evaluation.py          # Scoring scripts
│   └── results/
├── docs/                       # Documentation
└── README.md
```

---

## 🔧 Phase 1: Data Curation (Week 1-2)

### 1.1 Document Collection

**Target Sources:**
| Scheme | Source | Language |
|--------|--------|----------|
| Rythu Bharosa | agriculture.ap.gov.in | Telugu/English |
| Amma Vodi | amma-vodi.ap.gov.in | Telugu/English |
| Pension Kanuka | pensionkanuka.ap.gov.in | Telugu |
| YSR Asara | apwelfare.ap.gov.in | Telugu/English |
| Jagananna Vidya Deevena | jnanabhumi.ap.gov.in | Telugu/English |

**Collection Script:**
```python
# backend/utils/document_loader.py

import fitz  # PyMuPDF
from pathlib import Path
import json

class DocumentLoader:
    def __init__(self, raw_dir: str, processed_dir: str):
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)
    
    def extract_pdf_text(self, pdf_path: str) -> dict:
        """Extract text from PDF with metadata."""
        doc = fitz.open(pdf_path)
        pages = []
        for page_num, page in enumerate(doc):
            pages.append({
                "page": page_num + 1,
                "text": page.get_text(),
                "source": pdf_path
            })
        return {
            "filename": Path(pdf_path).name,
            "total_pages": len(pages),
            "pages": pages
        }
    
    def chunk_document(self, text: str, chunk_size: int = 500, overlap: int = 50) -> list:
        """Split document into overlapping chunks."""
        words = text.split()
        chunks = []
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        return chunks
```

### 1.2 Knowledge Base Schema

```json
{
  "scheme_id": "ap_rythu_bharosa_2024",
  "scheme_name": {
    "en": "Rythu Bharosa",
    "te": "రైతు భరోసా"
  },
  "eligibility": {
    "en": "All farmers with agricultural land in AP",
    "te": "ఆంధ్రప్రదేశ్‌లో వ్యవసాయ భూమి ఉన్న అన్ని రైతులు"
  },
  "benefits": {
    "amount": "₹13,500 per year",
    "disbursement": "3 installments"
  },
  "documents_required": ["Aadhaar", "Land Patta", "Bank Passbook"],
  "official_source": "https://agriculture.ap.gov.in",
  "last_updated": "2024-01-01",
  "clauses": [
    {
      "clause_id": "RB-2024-01",
      "text_en": "Farmers must own cultivable land...",
      "text_te": "రైతులు సాగు భూమిని కలిగి ఉండాలి..."
    }
  ]
}
```

### 1.3 Vector Database Setup

```python
# backend/services/embedding_service.py

import chromadb
from sentence_transformers import SentenceTransformer

class EmbeddingService:
    def __init__(self):
        self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        self.client = chromadb.PersistentClient(path="./data/chroma_db")
        self.collection = self.client.get_or_create_collection(
            name="teluguard_policies",
            metadata={"hnsw:space": "cosine"}
        )
    
    def add_documents(self, documents: list[dict]):
        """Add documents to vector database."""
        embeddings = self.model.encode([d["text"] for d in documents])
        self.collection.add(
            ids=[d["id"] for d in documents],
            embeddings=embeddings.tolist(),
            documents=[d["text"] for d in documents],
            metadatas=[d["metadata"] for d in documents]
        )
    
    def search(self, query: str, top_k: int = 3) -> list:
        """Search for relevant documents."""
        query_embedding = self.model.encode(query).tolist()
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        return results
```

---

## 🔧 Phase 2: RAG Pipeline (Week 3-4)

### 2.1 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER QUERY (Telugu)                       │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    EMBEDDING SERVICE                             │
│     paraphrase-multilingual-MiniLM-L12-v2                       │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      RETRIEVER (ChromaDB)                        │
│     Top-K relevant policy chunks with source citations          │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                        LLM GENERATOR                             │
│     Llama 3.2-1B / Phi-3 (via Ollama or HuggingFace)           │
│     Prompt: "Answer ONLY from the given context"                │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    GENERATED ANSWER (Telugu)                     │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 RAG Service Implementation

```python
# backend/services/rag_service.py

from .embedding_service import EmbeddingService
from .llm_service import LLMService

class RAGService:
    def __init__(self):
        self.embedder = EmbeddingService()
        self.llm = LLMService()
    
    def generate_answer(self, query: str, language: str = "te") -> dict:
        """Generate answer with source citations."""
        
        # Step 1: Retrieve relevant documents
        retrieved = self.embedder.search(query, top_k=3)
        
        # Step 2: Build context with citations
        context_parts = []
        sources = []
        for i, doc in enumerate(retrieved["documents"][0]):
            context_parts.append(f"[Source {i+1}]: {doc}")
            sources.append({
                "id": retrieved["ids"][0][i],
                "text": doc[:200] + "...",
                "metadata": retrieved["metadatas"][0][i]
            })
        
        context = "\n\n".join(context_parts)
        
        # Step 3: Generate answer with LLM
        prompt = self._build_prompt(query, context, language)
        answer = self.llm.generate(prompt)
        
        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "language": language
        }
    
    def _build_prompt(self, query: str, context: str, language: str) -> str:
        if language == "te":
            return f"""మీరు తెలుగు ప్రభుత్వ పథకాల సహాయకుడు. అధికారిక సమాచారం నుండి మాత్రమే సమాధానం ఇవ్వండి.

సందర్భం:
{context}

ప్రశ్న: {query}

సూచనలు:
1. సందర్భంలో లేని సమాచారం ఇవ్వకండి
2. మూలాన్ని ఉదహరించండి (ఉదా: [Source 1])
3. ఖచ్చితంగా తెలియకపోతే "నాకు ఖచ్చితంగా తెలియదు" అని చెప్పండి

సమాధానం:"""
        else:
            return f"""You are a Telugu government schemes assistant. Answer ONLY from official information.

Context:
{context}

Question: {query}

Instructions:
1. Do NOT provide information not in the context
2. Cite your sources (e.g., [Source 1])
3. If unsure, say "I don't have confirmed information"

Answer:"""
```

### 2.3 LLM Integration (Ollama)

```python
# backend/services/llm_service.py

import requests
from typing import Optional

class LLMService:
    def __init__(self, model: str = "llama3.2:1b", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
    
    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        """Generate response from local LLM."""
        response = requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": max_tokens,
                    "temperature": 0.3  # Lower for factual accuracy
                }
            }
        )
        return response.json()["response"]
```

---

## 🔧 Phase 3: Hallucination Detection (Week 5-6)

### 3.1 Judge-Verifier Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    GENERATED ANSWER                              │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                   SENTENCE SPLITTER                              │
│     Split answer into individual claims                          │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    NLI VERIFIER                                  │
│     For each claim:                                              │
│       Premise: Source document text                              │
│       Hypothesis: AI-generated claim                             │
│       Output: ENTAILMENT / CONTRADICTION / NEUTRAL              │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                  CONFIDENCE SCORER                               │
│     Score = (Entailed Claims / Total Claims) × 100              │
│     If Score < 70% → BLOCK ANSWER                               │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Verifier Implementation

```python
# backend/services/verifier_service.py

from transformers import AutoModelForSequenceClassification, AutoTokenizer
import torch

class VerifierService:
    def __init__(self):
        model_name = "cross-encoder/nli-deberta-v3-small"
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_name)
        self.labels = ["contradiction", "entailment", "neutral"]
    
    def verify_claim(self, premise: str, hypothesis: str) -> dict:
        """Verify if hypothesis is entailed by premise."""
        inputs = self.tokenizer(
            premise, hypothesis,
            return_tensors="pt",
            truncation=True,
            max_length=512
        )
        
        with torch.no_grad():
            logits = self.model(**inputs).logits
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
    
    def verify_answer(self, answer: str, sources: list[str], threshold: float = 0.7) -> dict:
        """Verify entire answer against sources."""
        # Split answer into sentences/claims
        claims = self._split_into_claims(answer)
        
        results = []
        verified_count = 0
        
        combined_source = " ".join(sources)
        
        for claim in claims:
            verification = self.verify_claim(combined_source, claim)
            is_verified = verification["label"] == "entailment" and verification["confidence"] > 0.5
            
            if is_verified:
                verified_count += 1
            
            results.append({
                "claim": claim,
                "verified": is_verified,
                "details": verification
            })
        
        overall_score = verified_count / len(claims) if claims else 0
        
        return {
            "overall_score": overall_score * 100,
            "is_safe": overall_score >= threshold,
            "claims": results,
            "summary": f"{verified_count}/{len(claims)} claims verified"
        }
    
    def _split_into_claims(self, text: str) -> list[str]:
        """Split text into individual claims."""
        # Simple sentence splitting (can be enhanced with spaCy)
        import re
        sentences = re.split(r'[.!?।]', text)
        return [s.strip() for s in sentences if len(s.strip()) > 10]
```

---

## 🔧 Phase 4: Cross-Lingual Fact-Linker (Week 7)

### 4.1 Translation Verification

```python
# backend/services/cross_lingual.py

from transformers import MarianMTModel, MarianTokenizer
from .verifier_service import VerifierService

class CrossLingualLinker:
    def __init__(self):
        # Telugu to English translator
        self.te_en_model = MarianMTModel.from_pretrained("Helsinki-NLP/opus-mt-te-en")
        self.te_en_tokenizer = MarianTokenizer.from_pretrained("Helsinki-NLP/opus-mt-te-en")
        self.verifier = VerifierService()
    
    def translate_te_to_en(self, text: str) -> str:
        """Translate Telugu text to English."""
        inputs = self.te_en_tokenizer(text, return_tensors="pt", truncation=True)
        outputs = self.te_en_model.generate(**inputs)
        return self.te_en_tokenizer.decode(outputs[0], skip_special_tokens=True)
    
    def verify_cross_lingual(self, telugu_answer: str, english_source: str) -> dict:
        """Verify Telugu answer matches English source."""
        # Translate Telugu answer to English
        translated = self.translate_te_to_en(telugu_answer)
        
        # Verify translated answer against English source
        verification = self.verifier.verify_claim(english_source, translated)
        
        return {
            "original_telugu": telugu_answer,
            "translated_english": translated,
            "verification": verification,
            "is_consistent": verification["label"] == "entailment"
        }
```

---

## 🔧 Phase 5: TeluBench Dataset (Week 8)

### 5.1 Dataset Structure

```json
{
  "version": "1.0",
  "description": "Telugu Government Schemes QA Benchmark",
  "total_pairs": 200,
  "categories": ["eligibility", "benefits", "documents", "process", "dates"],
  "data": [
    {
      "id": "TB-001",
      "scheme": "Rythu Bharosa",
      "question_te": "రైతు భరోసా పథకం కింద ఎంత మొత్తం అందిస్తారు?",
      "question_en": "How much amount is provided under Rythu Bharosa scheme?",
      "correct_answer_te": "సంవత్సరానికి ₹13,500 మూడు విడతలుగా అందిస్తారు",
      "correct_answer_en": "₹13,500 per year in three installments",
      "wrong_answer_te": "సంవత్సరానికి ₹10,000 ఒకే విడతలో అందిస్తారు",
      "wrong_answer_en": "₹10,000 per year in one installment",
      "source_clause": "RB-2024-BENEFIT-01",
      "difficulty": "easy",
      "hallucination_type": null
    },
    {
      "id": "TB-002",
      "scheme": "Amma Vodi",
      "question_te": "అమ్మ ఒడి పథకానికి ఎవరు అర్హులు?",
      "question_en": "Who is eligible for Amma Vodi scheme?",
      "correct_answer_te": "1వ తరగతి నుండి ఇంటర్మీడియేట్ వరకు చదువుతున్న పిల్లల తల్లులు",
      "correct_answer_en": "Mothers of children studying from Class 1 to Intermediate",
      "wrong_answer_te": "కేవలం 10వ తరగతి పిల్లల తల్లులు మాత్రమే",
      "wrong_answer_en": "Only mothers of Class 10 students",
      "source_clause": "AV-2024-ELIG-01",
      "difficulty": "medium",
      "hallucination_type": "fact_modification"
    }
  ]
}
```

### 5.2 Evaluation Script

```python
# benchmark/evaluation.py

import json
from backend.services.rag_service import RAGService
from backend.services.verifier_service import VerifierService

class TeluBenchEvaluator:
    def __init__(self, benchmark_path: str):
        with open(benchmark_path, 'r', encoding='utf-8') as f:
            self.benchmark = json.load(f)
        self.rag = RAGService()
        self.verifier = VerifierService()
    
    def evaluate(self) -> dict:
        """Run full evaluation on TeluBench."""
        results = {
            "total": len(self.benchmark["data"]),
            "correct": 0,
            "hallucinated": 0,
            "blocked": 0,
            "details": []
        }
        
        for item in self.benchmark["data"]:
            # Generate answer
            response = self.rag.generate_answer(item["question_te"])
            
            # Verify answer
            verification = self.verifier.verify_answer(
                response["answer"],
                [s["text"] for s in response["sources"]]
            )
            
            # Evaluate correctness
            is_correct = self._check_correctness(
                response["answer"],
                item["correct_answer_te"]
            )
            
            if not verification["is_safe"]:
                results["blocked"] += 1
            elif is_correct:
                results["correct"] += 1
            else:
                results["hallucinated"] += 1
            
            results["details"].append({
                "id": item["id"],
                "question": item["question_te"],
                "generated": response["answer"],
                "expected": item["correct_answer_te"],
                "verification_score": verification["overall_score"],
                "is_correct": is_correct,
                "was_blocked": not verification["is_safe"]
            })
        
        results["accuracy"] = results["correct"] / results["total"] * 100
        results["hallucination_rate"] = results["hallucinated"] / results["total"] * 100
        results["block_rate"] = results["blocked"] / results["total"] * 100
        
        return results
    
    def _check_correctness(self, generated: str, expected: str) -> bool:
        """Check if generated answer matches expected."""
        # Use NLI to check semantic similarity
        result = self.verifier.verify_claim(expected, generated)
        return result["label"] == "entailment" and result["confidence"] > 0.7
```

---

## 🔧 Phase 6: Web Interface (Week 9-10)

### 6.1 Features

| Feature | Description |
|---------|-------------|
| Voice Input | Web Speech API for Telugu voice recognition |
| Chat Interface | Premium chat UI with message history |
| Verification Badge | ✅ Verified / ⚠️ Unverified indicators per sentence |
| Source Panel | Collapsible panel showing official source documents |
| Language Toggle | Switch between Telugu and English |
| Confidence Meter | Visual indicator of answer reliability |

### 6.2 API Endpoints

```
POST /api/query
  Body: { "question": "string", "language": "te|en" }
  Response: { "answer": "string", "sources": [], "verification": {} }

GET /api/schemes
  Response: [{ "id": "string", "name": "string", "summary": "string" }]

GET /api/schemes/{scheme_id}
  Response: { "full_details": {} }

POST /api/voice
  Body: FormData with audio file
  Response: { "transcription": "string", "answer": "string" }
```

---

## 📊 Metrics & Evaluation

| Metric | Target | Measurement |
|--------|--------|-------------|
| Faithfulness | > 90% | % of claims entailed by sources |
| Answer Relevance | > 85% | Semantic similarity to expected |
| Hallucination Block Rate | > 80% | % of false answers blocked |
| Response Latency | < 3s | Time from query to response |
| Cross-Lingual Accuracy | > 85% | Telugu-English consistency |

---

## 🛠️ Technology Stack

| Component | Technology |
|-----------|------------|
| Backend | FastAPI (Python 3.11+) |
| Vector DB | ChromaDB |
| Embeddings | paraphrase-multilingual-MiniLM-L12-v2 |
| LLM | Llama 3.2-1B / Phi-3 (via Ollama) |
| NLI Verifier | cross-encoder/nli-deberta-v3-small |
| Translation | Helsinki-NLP/opus-mt-te-en |
| Frontend | Next.js 14 + TypeScript |
| Voice | Web Speech API / Whisper |

---

## 📅 Timeline

| Week | Phase | Deliverable |
|------|-------|-------------|
| 1-2 | Data Curation | 50+ policies in ChromaDB |
| 3-4 | RAG Pipeline | Working query-answer system |
| 5-6 | Verification | Hallucination detection layer |
| 7 | Cross-Lingual | Translation verification |
| 8 | TeluBench | 200+ Q&A evaluation dataset |
| 9-10 | Frontend | Voice-enabled web app |
| 11-12 | Testing & Polish | Full system evaluation |

---

## 🚀 Next Steps

1. **Immediate**: Set up backend with FastAPI + ChromaDB
2. **This Week**: Collect 10 government scheme PDFs
3. **Milestone 1**: Working RAG demo with 3 schemes

Ready to begin implementation!
