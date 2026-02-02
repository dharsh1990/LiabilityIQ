"""
Utility script to regenerate PDFs for existing claims.
"""
import os
import json
import sys
from datetime import datetime

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.models import Document
from src.data_generators.synthetic_claim_generator import SyntheticClaimGenerator
from src.utils.pdf_generator import PDFGenerator

def regenerate_pdfs_for_claim(claim_id: str):
    """Regenerate PDFs for a specific claim."""
    claim_file = os.path.join("data/synthetic", f"{claim_id}.json")
    
    if not os.path.exists(claim_file):
        print(f"Claim {claim_id} not found")
        return False
    
    # Load claim data
    with open(claim_file, 'r') as f:
        claim_data = json.load(f)
    
    # Initialize generators
    pdf_generator = PDFGenerator()
    
    # Regenerate PDFs for each document
    documents_updated = []
    for doc_data in claim_data.get("documents", []):
        doc_data["created_date"] = datetime.fromisoformat(doc_data["created_date"])
        doc_data["received_date"] = datetime.fromisoformat(doc_data["received_date"])
        doc = Document(**doc_data)
        
        # Generate PDF
        try:
            pdf_path = pdf_generator.create_pdf(
                document_id=doc.document_id,
                title=doc.title,
                content=doc.content,
                document_type=doc.document_type.value,
                claim_id=claim_id,
                created_date=doc.created_date,
                metadata=doc.metadata
            )
            doc.file_path = pdf_path
            print(f"  [OK] Generated PDF for {doc.document_id}")
        except Exception as e:
            print(f"  [ERROR] Error generating PDF for {doc.document_id}: {e}")
        
        documents_updated.append(doc)
    
    # Save updated documents with file_paths
    claim_data["documents"] = [doc.model_dump() for doc in documents_updated]
    
    with open(claim_file, 'w') as f:
        json.dump(claim_data, f, indent=2, default=str)
    
    print(f"[OK] Updated claim {claim_id} with PDF file paths")
    return True

def regenerate_all_pdfs():
    """Regenerate PDFs for all claims."""
    claim_files = [f for f in os.listdir("data/synthetic") if f.endswith('.json')]
    
    print(f"Found {len(claim_files)} claims")
    print("=" * 60)
    
    for claim_file in claim_files:
        claim_id = claim_file.replace('.json', '')
        print(f"\nProcessing {claim_id}...")
        regenerate_pdfs_for_claim(claim_id)
    
    print("\n" + "=" * 60)
    print("PDF regeneration complete!")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        claim_id = sys.argv[1]
        regenerate_pdfs_for_claim(claim_id)
    else:
        regenerate_all_pdfs()
