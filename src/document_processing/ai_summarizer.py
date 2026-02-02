"""
AI-powered document summarizer that integrates with LLM service.
"""
from typing import List, Dict, Any
from datetime import datetime

from src.models import Document, Entity, TimelineEvent, ConsolidatedFacts
from src.ai.llm_service import LLMService


class AISummarizer:
    """AI-powered document summarizer."""
    
    def __init__(self, llm_service: LLMService):
        """
        Initialize AI summarizer.
        
        Args:
            llm_service: LLMService instance
        """
        self.llm_service = llm_service
        self.use_ai = llm_service.use_ai
    
    def summarize_documents(self, documents: List[Document], progress_callback=None) -> Dict[str, str]:
        """
        Generate AI-powered summaries per document.
        
        Args:
            documents: List of documents
            progress_callback: Optional callback for progress updates
        
        Returns:
            Dictionary mapping document_id to summary
        """
        summaries = {}
        total = len(documents)
        
        for i, doc in enumerate(documents):
            if progress_callback:
                progress_callback({
                    "stage": "summarizing",
                    "document": doc.document_id,
                    "progress": (i + 1) / total,
                    "message": f"Summarizing {doc.document_type.value}..."
                })
            
            if self.use_ai:
                summary = self.llm_service.summarize_document(
                    doc.content,
                    doc.document_type.value,
                    doc.claim_id
                )
            else:
                # Fallback to simple extraction
                summary = doc.content[:200] + "..." if len(doc.content) > 200 else doc.content
            
            summaries[doc.document_id] = summary
        
        return summaries
    
    def extract_facts_with_ai(self, documents: List[Document], progress_callback=None) -> Dict[str, Any]:
        """
        Extract facts using AI.
        
        Args:
            documents: List of documents
            progress_callback: Optional callback for progress updates
        
        Returns:
            Dictionary with extracted entities
        """
        if progress_callback:
            progress_callback({
                "stage": "extracting",
                "progress": 0.5,
                "message": "Extracting entities using AI..."
            })
        
        if not self.use_ai:
            return {}
        
        doc_dicts = [
            {
                "type": doc.document_type.value,
                "content": doc.content,
                "id": doc.document_id
            }
            for doc in documents
        ]
        
        return self.llm_service.extract_entities(doc_dicts)
