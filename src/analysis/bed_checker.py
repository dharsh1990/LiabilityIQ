"""
Baseline Expectations Document cross-check module (FR-4).
"""
import yaml
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
import re

from src.models import Document, ConsolidatedFacts, ScoringResult, ReadinessIndex


class BEDChecker:
    """Cross-checks consolidated facts against Baseline Expectations Document."""
    
    def __init__(self, bed_path: str = "data/bed/motor_claims_bed.yaml", reload_on_check: bool = True):
        """
        Initialize BED checker.
        
        Args:
            bed_path: Path to BED YAML file
            reload_on_check: If True, reload BED on each check (allows live updates)
        """
        self.bed_path = bed_path
        self.reload_on_check = reload_on_check
        self.bed = self._load_bed()
    
    def _load_bed(self) -> Dict[str, Any]:
        """Load the BED from YAML file."""
        with open(self.bed_path, 'r') as f:
            return yaml.safe_load(f)
    
    def reload_bed(self):
        """Reload the BED from file (useful after edits)."""
        self.bed = self._load_bed()
    
    def save_bed(self, bed_data: Dict[str, Any]):
        """Save BED data to file."""
        with open(self.bed_path, 'w') as f:
            yaml.dump(bed_data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
        self.bed = bed_data
    
    def check_requirements(
        self, 
        documents: List[Document], 
        facts: ConsolidatedFacts
    ) -> ReadinessIndex:
        """
        Compare consolidated facts against BED requirements.
        
        Args:
            documents: List of documents
            facts: Consolidated facts
        
        Returns:
            ReadinessIndex with scores
        """
        # Reload BED if configured to do so (allows live updates)
        if self.reload_on_check:
            self.reload_bed()
        
        scoring_results = []
        
        for req in self.bed["requirements"]:
            result = self._check_requirement(req, documents, facts)
            scoring_results.append(result)
        
        # Calculate overall scores
        existence_scores = [r.existence_score for r in scoring_results]
        completeness_scores = [r.completeness_score for r in scoring_results]
        quality_scores = [r.quality_score for r in scoring_results]
        
        avg_existence = sum(existence_scores) / len(existence_scores) if existence_scores else 0
        avg_completeness = sum(completeness_scores) / len(completeness_scores) if completeness_scores else 0
        avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0
        
        # Calculate overall readiness index
        weights = self.bed["scoring_weights"]
        overall_score = (
            avg_existence * weights["existence"] +
            avg_completeness * weights["completeness"] +
            avg_quality * weights["quality"]
        ) * 100
        
        # Determine confidence level
        thresholds = self.bed["readiness_thresholds"]
        if overall_score >= thresholds["high"]:
            confidence_level = "High"
        elif overall_score >= thresholds["medium"]:
            confidence_level = "Medium"
        else:
            confidence_level = "Low"
        
        return ReadinessIndex(
            overall_score=overall_score,
            confidence_level=confidence_level,
            existence_score=avg_existence * 100,
            completeness_score=avg_completeness * 100,
            quality_score=avg_quality * 100,
            breakdown=scoring_results
        )
    
    def _check_requirement(
        self, 
        requirement: Dict[str, Any], 
        documents: List[Document], 
        facts: ConsolidatedFacts
    ) -> ScoringResult:
        """Check a single requirement against documents and facts."""
        req_id = requirement["requirement_id"]
        req_name = requirement["requirement_name"]
        
        # Check existence
        existence_score, existence_hits, existence_misses = self._check_existence(
            requirement, documents, facts
        )
        
        # Check completeness
        completeness_score, completeness_hits, completeness_misses = self._check_completeness(
            requirement, documents, facts
        )
        
        # Check quality
        quality_score, quality_hits, quality_misses = self._check_quality(
            requirement, documents, facts
        )
        
        # Calculate overall score for this requirement
        weights = self.bed["scoring_weights"]
        overall_score = (
            existence_score * weights["existence"] +
            completeness_score * weights["completeness"] +
            quality_score * weights["quality"]
        )
        
        rationale = f"Existence: {existence_score:.2f}, Completeness: {completeness_score:.2f}, Quality: {quality_score:.2f}"
        
        return ScoringResult(
            requirement_id=req_id,
            requirement_name=req_name,
            existence_score=existence_score,
            completeness_score=completeness_score,
            quality_score=quality_score,
            overall_score=overall_score,
            rationale=rationale,
            rule_hits=existence_hits + completeness_hits + quality_hits,
            rule_misses=existence_misses + completeness_misses + quality_misses
        )
    
    def _check_existence(
        self, 
        requirement: Dict[str, Any], 
        documents: List[Document], 
        facts: ConsolidatedFacts
    ) -> Tuple[float, List[str], List[str]]:
        """Check if required document/field exists."""
        req_name = requirement["requirement_name"].lower()
        hits = []
        misses = []
        
        # Check if requirement is actually required
        is_required = requirement.get("required", True)
        stage = requirement.get("stage", "")
        
        # Skip non-required documents or post-adjudication documents
        if not is_required or (stage == "Post-Adjudication"):
            # For optional documents, return partial score if found
            doc_type_mapping = {
                "fnol": "FNOL",
                "first notice of loss": "FNOL",
                "claimant statement": "Claimant Statement",
                "police report": "Police Report",
                "repair quote": "Repair Quote",
            }
            doc_type = doc_type_mapping.get(req_name)
            if doc_type:
                found = any(doc.document_type.value == doc_type for doc in documents)
                if found:
                    hits.append(f"Optional document type '{doc_type}' found")
                    return 1.0, hits, []  # Full score if found
                else:
                    hits.append(f"Optional document '{doc_type}' not required at this stage")
                    return 1.0, hits, []  # Full score even if not found (optional)
        
        # Map requirement names to document types
        doc_type_mapping = {
            "fnol": "FNOL",
            "first notice of loss": "FNOL",
            "claimant statement": "Claimant Statement",
            "police report": "Police Report",
            "repair quote": "Repair Quote",
        }
        
        # Check if document type exists
        doc_type = doc_type_mapping.get(req_name)
        if doc_type:
            found = any(doc.document_type.value == doc_type for doc in documents)
            if found:
                hits.append(f"Document type '{doc_type}' found")
            else:
                misses.append(f"Required document type '{doc_type}' not found")
        
        # Check expected fields
        expected_fields = requirement.get("expected_fields", [])
        all_content = " ".join([doc.content for doc in documents])
        
        field_scores = []
        for field in expected_fields:
            field_lower = field.lower().replace("_", " ")
            # Simple keyword matching (in production would use more sophisticated NLP)
            if field_lower in all_content.lower() or field in all_content:
                hits.append(f"Field '{field}' found")
                field_scores.append(1.0)
            else:
                misses.append(f"Field '{field}' not found")
                field_scores.append(0.0)
        
        if expected_fields:
            existence_score = sum(field_scores) / len(expected_fields)
        else:
            existence_score = 1.0 if hits else 0.0
        
        return existence_score, hits, misses
    
    def _check_completeness(
        self, 
        requirement: Dict[str, Any], 
        documents: List[Document], 
        facts: ConsolidatedFacts
    ) -> Tuple[float, List[str], List[str]]:
        """Check completeness of required fields."""
        expected_fields = requirement.get("expected_fields", [])
        threshold = requirement.get("completeness_threshold", 0.8)
        
        hits = []
        misses = []
        
        all_content = " ".join([doc.content for doc in documents])
        
        field_completeness = []
        for field in expected_fields:
            field_lower = field.lower().replace("_", " ")
            # Check if field appears and has a value
            patterns = [
                rf"{field_lower}:\s*([^\n]+)",
                rf"{field}:\s*([^\n]+)",
            ]
            
            found = False
            for pattern in patterns:
                match = re.search(pattern, all_content, re.IGNORECASE)
                if match and match.group(1).strip().lower() not in ["n/a", "not provided", "unknown", ""]:
                    found = True
                    hits.append(f"Field '{field}' has value")
                    field_completeness.append(1.0)
                    break
            
            if not found:
                misses.append(f"Field '{field}' missing or incomplete")
                field_completeness.append(0.0)
        
        if field_completeness:
            completeness_score = sum(field_completeness) / len(field_completeness)
        else:
            completeness_score = 1.0
        
        # Apply threshold
        if completeness_score >= threshold:
            hits.append(f"Completeness meets threshold ({threshold})")
        else:
            misses.append(f"Completeness below threshold ({threshold})")
        
        return completeness_score, hits, misses
    
    def _check_quality(
        self, 
        requirement: Dict[str, Any], 
        documents: List[Document], 
        facts: ConsolidatedFacts
    ) -> Tuple[float, List[str], List[str]]:
        """Check quality criteria."""
        quality_criteria = requirement.get("quality_criteria", [])
        threshold = requirement.get("quality_threshold", 0.8)
        
        hits = []
        misses = []
        quality_scores = []
        
        for criterion in quality_criteria:
            score, criterion_hits, criterion_misses = self._evaluate_quality_criterion(
                criterion, requirement, documents, facts
            )
            quality_scores.append(score)
            hits.extend(criterion_hits)
            misses.extend(criterion_misses)
        
        if quality_scores:
            quality_score = sum(quality_scores) / len(quality_scores)
        else:
            quality_score = 1.0
        
        return quality_score, hits, misses
    
    def _evaluate_quality_criterion(
        self, 
        criterion: str, 
        requirement: Dict[str, Any], 
        documents: List[Document], 
        facts: ConsolidatedFacts
    ) -> Tuple[float, List[str], List[str]]:
        """Evaluate a single quality criterion."""
        criterion_lower = criterion.lower()
        hits = []
        misses = []
        score = 0.0
        
        # Check for time-based criteria
        if "within" in criterion_lower and "days" in criterion_lower:
            # Extract number of days
            days_match = re.search(r"within (\d+) days", criterion_lower)
            if days_match:
                max_days = int(days_match.group(1))
                
                # Find relevant document
                req_name = requirement["requirement_name"].lower()
                doc_type_mapping = {
                    "fnol": "FNOL",
                    "claimant statement": "Claimant Statement",
                    "police report": "Police Report",
                    "repair quote": "Repair Quote",
                }
                
                doc_type = doc_type_mapping.get(req_name)
                if doc_type:
                    relevant_docs = [d for d in documents if d.document_type.value == doc_type]
                    if relevant_docs and facts.incident_datetime:
                        doc_date = relevant_docs[0].created_date
                        days_diff = (doc_date - facts.incident_datetime).days
                        
                        if days_diff <= max_days:
                            score = 1.0
                            hits.append(f"Document submitted within {max_days} days ({days_diff} days)")
                        else:
                            score = max(0.0, 1.0 - (days_diff - max_days) / max_days)
                            misses.append(f"Document submitted {days_diff} days after incident (threshold: {max_days})")
        
        # Check for signature
        elif "signature" in criterion_lower:
            all_content = " ".join([doc.content for doc in documents])
            if "signature" in all_content.lower() or "[signature]" in all_content:
                score = 1.0
                hits.append("Signature present")
            else:
                score = 0.0
                misses.append("Signature missing")
        
        # Check for consistency
        elif "consistent" in criterion_lower:
            if "date" in criterion_lower:
                # Check date consistency
                dates = []
                for doc in documents:
                    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", doc.content)
                    if date_match:
                        dates.append(date_match.group(1))
                
                if len(set(dates)) <= 2:  # Allow some variation
                    score = 1.0
                    hits.append("Dates are consistent")
                else:
                    score = 0.5
                    misses.append("Date inconsistencies detected")
            
            elif "location" in criterion_lower:
                # Check location consistency (simplified)
                locations = []
                for doc in documents:
                    loc_match = re.search(r"Location:\s*([^\n]+)", doc.content, re.IGNORECASE)
                    if loc_match:
                        locations.append(loc_match.group(1).strip().lower())
                
                if len(set(locations)) <= 1:
                    score = 1.0
                    hits.append("Locations are consistent")
                else:
                    score = 0.5
                    misses.append("Location inconsistencies detected")
        
        # Default: assume met if criterion mentions something that exists
        else:
            all_content = " ".join([doc.content for doc in documents])
            if any(word in all_content.lower() for word in criterion_lower.split() if len(word) > 3):
                score = 0.8
                hits.append(f"Criterion '{criterion}' appears satisfied")
            else:
                score = 0.5
                misses.append(f"Criterion '{criterion}' not clearly satisfied")
        
        return score, hits, misses
