"""
AI/LLM service for document summarization and analysis.
Supports OpenAI API with fallback to local/alternative models.
"""
import os
import json
from typing import Optional, Dict, Any, List
from datetime import datetime

# Try to load .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, skip

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    OpenAI = None


class LLMService:
    """Service for AI-powered document analysis."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini", use_ai: bool = True):
        """
        Initialize LLM service.
        
        Args:
            api_key: OpenAI API key (or set OPENAI_API_KEY env var)
            model: Model to use (gpt-4o-mini, gpt-4, etc.)
            use_ai: Whether to use AI (False falls back to pattern matching)
        """
        self.use_ai = use_ai and OPENAI_AVAILABLE
        self.model = model
        
        if self.use_ai:
            self.api_key = api_key or os.getenv("OPENAI_API_KEY")
            if self.api_key and OpenAI:
                self.client = OpenAI(api_key=self.api_key)
            else:
                print("Warning: OPENAI_API_KEY not set. Falling back to pattern matching.")
                self.use_ai = False
                self.client = None
        else:
            self.client = None
    
    def summarize_document(self, document_content: str, document_type: str, claim_id: str) -> str:
        """
        Generate AI-powered summary of a document.
        
        Args:
            document_content: Full document text
            document_type: Type of document (FNOL, Statement, etc.)
            claim_id: Claim ID for context
        
        Returns:
            Concise summary
        """
        if not self.use_ai:
            return self._fallback_summary(document_content, document_type)
        
        try:
            prompt = f"""You are an expert insurance claims analyst. Summarize the following {document_type} document for claim {claim_id}.

Focus on:
- Key facts about the incident
- Important dates, locations, and parties involved
- Damage descriptions
- Any notable details or concerns

Document Content:
{document_content[:4000]}  # Limit to avoid token limits

Provide a concise, factual summary (2-3 sentences):"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a professional insurance claims analyst. Provide clear, factual summaries."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=200
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            print(f"AI summarization failed: {e}. Using fallback.")
            return self._fallback_summary(document_content, document_type)
    
    def extract_entities(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Extract structured entities using AI.
        
        Args:
            documents: List of document dictionaries with content
        
        Returns:
            Dictionary with extracted entities
        """
        if not self.use_ai:
            return {}
        
        try:
            # Combine document contents
            combined_content = "\n\n---\n\n".join([
                f"Document {i+1} ({doc.get('type', 'Unknown')}):\n{doc.get('content', '')[:2000]}"
                for i, doc in enumerate(documents[:5])  # Limit to first 5 docs
            ])
            
            prompt = f"""Extract structured information from these insurance claim documents.

Extract and return as JSON:
{{
    "claimants": ["list of claimant names"],
    "drivers": ["list of driver names"],
    "vehicles": ["list of vehicle descriptions"],
    "incident_date": "YYYY-MM-DD HH:MM or null",
    "incident_location": "address or null",
    "police_event_number": "number or null",
    "policy_number": "number or null",
    "damage_areas": ["list of damage descriptions"],
    "witnesses": ["list of witness names"],
    "registration_numbers": ["list of registration numbers"]
}}

Documents:
{combined_content}

Return only valid JSON:"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a data extraction specialist. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            result_text = response.choices[0].message.content.strip()
            # Try to extract JSON from response
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()
            
            return json.loads(result_text)
        
        except Exception as e:
            print(f"AI entity extraction failed: {e}. Using fallback.")
            return {}
    
    def analyze_risk(self, consolidated_facts: Dict[str, Any], documents_summary: str) -> List[Dict[str, Any]]:
        """
        Analyze risks using AI.
        
        Args:
            consolidated_facts: Consolidated facts dictionary
            documents_summary: Summary of all documents
        
        Returns:
            List of risk dictionaries
        """
        if not self.use_ai:
            return []
        
        try:
            prompt = f"""Analyze this insurance claim for potential risks and issues.

Consolidated Facts:
{json.dumps(consolidated_facts, indent=2)[:2000]}

Document Summary:
{documents_summary[:1000]}

Identify potential risks such as:
- Late submissions
- Missing critical information
- Inconsistencies
- Unusual patterns
- Quality concerns

Return as JSON array:
[
    {{
        "risk_type": "type of risk",
        "description": "detailed description",
        "severity": "High/Medium/Low",
        "confidence": 0.0-1.0,
        "indicators": ["list of indicators"]
    }}
]

Return only valid JSON array:"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a risk analyst. Return only valid JSON arrays."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=800
            )
            
            result_text = response.choices[0].message.content.strip()
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()
            
            return json.loads(result_text)
        
        except Exception as e:
            print(f"AI risk analysis failed: {e}. Using fallback.")
            return []
    
    def generate_recommendations(self, gaps: List[Dict], conflicts: List[Dict], risks: List[Dict]) -> List[Dict[str, Any]]:
        """
        Generate recommendations using AI.
        
        Args:
            gaps: List of gap dictionaries
            conflicts: List of conflict dictionaries
            risks: List of risk dictionaries
        
        Returns:
            List of recommendation dictionaries
        """
        if not self.use_ai:
            return []
        
        try:
            context = {
                "gaps": gaps[:5],  # Limit for token efficiency
                "conflicts": conflicts[:5],
                "risks": risks[:5]
            }
            
            prompt = f"""Based on this claim analysis, generate actionable recommendations for the claims consultant.

Issues Identified:
{json.dumps(context, indent=2)[:2000]}

Generate recommendations as JSON array:
[
    {{
        "action": "specific action to take",
        "description": "detailed description",
        "priority": "High/Medium/Low",
        "rationale": "why this is recommended",
        "templated_outreach": "optional templated message for outreach"
    }}
]

Return only valid JSON array:"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a claims consultant advisor. Provide actionable recommendations."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=600
            )
            
            result_text = response.choices[0].message.content.strip()
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()
            
            return json.loads(result_text)
        
        except Exception as e:
            print(f"AI recommendation generation failed: {e}. Using fallback.")
            return []
    
    def _fallback_summary(self, content: str, doc_type: str) -> str:
        """Fallback summary using simple text extraction."""
        # Use first 200 characters as summary
        summary = content[:200].strip()
        if len(content) > 200:
            summary += "..."
        return summary
