"""
Document retrieval module (FR-1).
"""
from datetime import datetime
from typing import List, Optional
import json
import os

from src.models import Document, DocumentStatus


class DocumentRetriever:
    """Retrieves all documents linked to a claim."""
    
    def __init__(self, data_dir: str = "data/synthetic"):
        self.data_dir = data_dir
        try:
            os.makedirs(data_dir, exist_ok=True)
        except (OSError, PermissionError):
            pass  # Read-only filesystem on serverless platforms
    
    def retrieve_documents(
        self, 
        claim_id: str, 
        point_x: Optional[datetime] = None
    ) -> List[Document]:
        """
        Retrieve all documents for a claim with status timestamp <= Point X.
        
        Args:
            claim_id: The claim ID
            point_x: Optional cutoff timestamp (defaults to now)
        
        Returns:
            List of Document objects
        """
        if point_x is None:
            point_x = datetime.now()
        
        # Try in-memory storage first (for serverless/Vercel)
        claim_data = None
        try:
            # Try to access in-memory storage via sys.modules to avoid circular imports
            import sys
            if 'web_app' in sys.modules:
                web_app_module = sys.modules['web_app']
                if hasattr(web_app_module, '_in_memory_claims'):
                    if claim_id in web_app_module._in_memory_claims:
                        claim_data = web_app_module._in_memory_claims[claim_id]
        except (AttributeError, KeyError):
            pass
        
        # Fall back to file system (for local development)
        if claim_data is None:
            claim_file = os.path.join(self.data_dir, f"{claim_id}.json")
            if os.path.exists(claim_file):
                try:
                    with open(claim_file, 'r') as f:
                        claim_data = json.load(f)
                except (OSError, PermissionError, json.JSONDecodeError):
                    return []
            else:
                return []
        
        documents = []
        for doc_data in claim_data.get("documents", []):
            # Convert datetime strings back to datetime objects (if they're strings)
            # When loading from in-memory storage, they might already be datetime objects
            if isinstance(doc_data.get("created_date"), str):
                doc_data["created_date"] = datetime.fromisoformat(doc_data["created_date"])
            elif not isinstance(doc_data.get("created_date"), datetime):
                # If it's neither string nor datetime, skip or use default
                continue
                
            if isinstance(doc_data.get("received_date"), str):
                doc_data["received_date"] = datetime.fromisoformat(doc_data["received_date"])
            elif not isinstance(doc_data.get("received_date"), datetime):
                # If it's neither string nor datetime, use created_date as fallback
                doc_data["received_date"] = doc_data.get("created_date", datetime.now())
            
            # Filter by point_x
            if doc_data["created_date"] <= point_x:
                doc = Document(**doc_data)
                documents.append(doc)
        
        return sorted(documents, key=lambda x: x.created_date)
    
    def save_claim_documents(self, claim_id: str, documents: List[Document], incident_date: str = None):
        """Save claim documents to file (for MVP)."""
        claim_file = os.path.join(self.data_dir, f"{claim_id}.json")
        
        claim_data = {
            "claim_id": claim_id,
            "documents": [doc.model_dump() for doc in documents]
        }
        
        # Include incident date if provided
        if incident_date:
            claim_data["incident_date"] = incident_date
        
        with open(claim_file, 'w') as f:
            json.dump(claim_data, f, indent=2, default=str)
