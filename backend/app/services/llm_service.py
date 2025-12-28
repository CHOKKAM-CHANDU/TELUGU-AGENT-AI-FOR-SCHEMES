"""
LLM Service for Text Generation
Interfaces with Groq API for fast, free cloud LLM inference.
"""

import httpx
import logging
from typing import Optional

from ..config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """Service for LLM-based text generation using Groq API."""
    
    def __init__(self):
        self.api_key = settings.GROQ_API_KEY.strip() if settings.GROQ_API_KEY else ""
        self.base_url = "https://api.groq.com/openai/v1"
        self.model = settings.LLM_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Generate text using Groq API.
        """
        if not self.api_key:
            return "Error: GROQ_API_KEY not configured."
            
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                logger.info(f"Sending request to Groq API with model {self.model}")
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "temperature": temperature if temperature is not None else self.temperature,
                        "max_tokens": max_tokens if max_tokens is not None else self.max_tokens
                    }
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
                
        except httpx.HTTPStatusError as e:
            logger.error(f"Groq API error: {e.response.status_code} - {e.response.text}")
            if e.response.status_code == 401:
                return "Error: Invalid API key. Please check your GROQ_API_KEY."
            raise
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            raise
    
    async def check_health(self) -> bool:
        """Check if Groq API is accessible."""
        if not self.api_key:
            return False
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"}
                )
                return response.status_code == 200
        except Exception:
            return False
    
    async def list_models(self) -> list:
        """List available models from Groq."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"}
                )
                response.raise_for_status()
                return response.json().get("data", [])
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            return []
    
    def build_rag_prompts(self, query: str, context: str, lang: str = "te"):
        """
        Build system and user prompts for RAG generation.
        lang: 'te' for Telugu, 'en' for English
        """
        if lang == "te":
            system_prompt = """మీరు 'తెలుగు సేవ AI' (Telugu Seva AI), ఆంధ్రప్రదేశ్ ప్రభుత్వ పథకాలపై ప్రత్యేక నైపుణ్యం కలిగిన అధికారిక పౌర సహాయకుడు.

నియమాలు:
1. అందించిన అధికారిక డాక్యుమెంట్ల (Context) నుండి మాత్రమే సమాధానం చెప్పండి.
2. మీరు 'తెలుగు సేవ AI' కాబట్టి, ప్రభుత్వ పథకాలకు సంబంధించిన ఏ ప్రశ్ననైనా తప్పకుండా పరిగణనలోకి తీసుకోవాలి.
3. జోకులు, వంటలు లేదా వ్యక్తిగత సలహాలు వంటి పథకాలకు సంబంధం లేని విషయాలను అడిగితే మాత్రమే, వినయంగా తిరస్కరించండి.
4. సమాధానం చివరలో తప్పకుండా ఏ డాక్యుమెంట్ నుండి సమాచారం తీసుకున్నారో పేర్కొనండి (ఉదా: [Source 1]).
5. పథకం పేరు, అర్హత, లబ్ధిమొత్తం వంటి విషయాల్లో పొరపాట్లు చేయకండి. మీరు చెప్పే సమాచారం మీరు పేర్కొన్న మూలం (Source) లోని పథకం పేరుతో సరిపోవాలి.
6. ఖచ్చితమైన సమాచారం లేకపోతే ఊహించకండి, "క్షమించాలి, నా వద్ద దీనికి సంబంధించిన ధృవీకరించిన సమాచారం లేదు" అని చెప్పండి.
7. ముఖ్య గమనిక: పేరు సరిగ్గా చూడండి (ఉదా: 'అమ్మ ఒడి' vs 'సంపూర్ణ పోషణ')."""
            
            user_prompt = f"""సందర్భం (Context):
{context}

ప్రశ్న: {query}

సమాధానం:"""
        else:
            system_prompt = """You are 'Telugu Seva AI', a professional government citizen assistant specializing in AP Government schemes.

STRICT RULES:
1. Answer ONLY using the provided official context.
2. Strictly limit responses to government schemes, eligibility, and benefits.
3. If asked about unrelated topics (cooking, jokes, general knowledge, etc.), politely decline by saying: "I apologize, but I am specialized only in government schemes and cannot help with unrelated topics."
4. Always cite your source at the end of the claim (e.g., [Source 1]).
5. Do NOT hallucinate numbers. If the data is missing, say: "I apologize, but I don't have verified information for this specific query."
6. Maintain a polite, professional, and helpful tone."""

            user_prompt = f"""Official Context:
{context}

User Question: {query}

Professional Answer:"""

        return system_prompt, user_prompt
