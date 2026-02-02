"""Test pre-adjudication document generation."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.data_generators.synthetic_claim_generator import SyntheticClaimGenerator

gen = SyntheticClaimGenerator()
claim = gen.generate_full_claim(pre_adjudication=True)

print(f"Generated claim: {claim['claim_id']}")
print(f"Number of documents: {len(claim['documents'])}")
print("\nDocument types:")
for doc in claim['documents']:
    print(f"  - {doc['document_type']}")

# Check for repair quotes
repair_quotes = [d for d in claim['documents'] if 'Repair' in d['document_type']]
if repair_quotes:
    print(f"\nWARNING: Found {len(repair_quotes)} repair quote(s) - should not be in pre-adjudication!")
else:
    print("\n[OK] No repair quotes found (correct for pre-adjudication)")
