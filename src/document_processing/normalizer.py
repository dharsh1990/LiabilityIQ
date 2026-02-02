"""
Document normalization and classification module (FR-2).
"""
import hashlib
from typing import List, Dict, Tuple
from datetime import datetime

from src.models import Document, DocumentType, DocumentStatus


class DocumentNormalizer:
    """Normalizes and classifies documents."""
    
    def normalize_and_classify(self, documents: List[Document]) -> List[Document]:
        """
        Normalize and classify documents.
        
        Args:
            documents: List of raw documents
        
        Returns:
            List of normalized and classified documents
        """
        normalized = []
        seen_content = set()
        
        for doc in documents:
            # Extract embedded text (already done in MVP, but would use OCR here)
            # Classify document type
            doc.document_type = self._classify_document_type(doc)
            
            # Generate checksum
            doc.checksum = self._generate_checksum(doc.content)
            
            # Check for duplicates
            if doc.checksum in seen_content:
                doc.metadata["is_duplicate"] = True
                doc.metadata["duplicate_of"] = [d.document_id for d in normalized if d.checksum == doc.checksum]
            else:
                seen_content.add(doc.checksum)
                doc.metadata["is_duplicate"] = False
            
            # Extract core metadata
            self._extract_metadata(doc)
            
            # Update status
            doc.status = DocumentStatus.PROCESSED
            
            normalized.append(doc)
        
        return normalized
    
    def _classify_document_type(self, doc: Document) -> DocumentType:
        """Classify document type based on content and title."""
        content_lower = doc.content.lower()
        title_lower = doc.title.lower()
        
        # Check title first
        if "fnol" in title_lower or "first notice" in title_lower:
            return DocumentType.FNOL
        elif "police" in title_lower or "event number" in content_lower:
            return DocumentType.POLICE_REPORT
        elif "quote" in title_lower or "repair quote" in content_lower:
            return DocumentType.REPAIR_QUOTE
        elif "invoice" in title_lower:
            return DocumentType.REPAIR_INVOICE
        elif "statement" in title_lower:
            if "claimant" in title_lower or "claimant" in content_lower[:200]:
                return DocumentType.CLAIMANT_STATEMENT
            elif "third party" in title_lower:
                return DocumentType.THIRD_PARTY_STATEMENT
            else:
                return DocumentType.INSURED_STATEMENT
        elif "email" in title_lower or "@" in content_lower[:100]:
            return DocumentType.CORRESPONDENCE_EMAIL
        elif "sms" in title_lower or "text message" in content_lower[:100]:
            return DocumentType.CORRESPONDENCE_SMS
        elif "call" in title_lower or "transcript" in title_lower:
            return DocumentType.CALL_TRANSCRIPT
        elif "photo" in title_lower or "image" in title_lower:
            return DocumentType.PHOTO
        elif "medical" in title_lower:
            return DocumentType.MEDICAL_REPORT
        elif "broker" in title_lower:
            return DocumentType.BROKER_SUBMISSION
        elif "telematics" in title_lower:
            return DocumentType.TELEMATICS
        
        # Default based on existing type
        return doc.document_type
    
    def _generate_checksum(self, content: str) -> str:
        """Generate checksum for content."""
        return hashlib.md5(content.encode()).hexdigest()
    
    def _extract_metadata(self, doc: Document):
        """Extract core metadata from document."""
        # Extract page count (estimate based on content length)
        if "page_count" not in doc.metadata:
            estimated_pages = max(1, len(doc.content) // 2000)
            doc.page_count = estimated_pages
        
        # Extract author if not present
        if not doc.author:
            # Try to extract from content
            lines = doc.content.split('\n')
            for line in lines[:10]:
                if "author" in line.lower() or "by:" in line.lower():
                    parts = line.split(':')
                    if len(parts) > 1:
                        doc.author = parts[1].strip()
                        break
