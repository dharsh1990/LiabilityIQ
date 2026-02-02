"""
Risk, gap, and conflict detection module (FR-5).
"""
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from difflib import SequenceMatcher

from src.models import Document, ConsolidatedFacts, Gap, Conflict, Risk


class RiskDetector:
    """Detects risks, gaps, and conflicts in claim documentation."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.risk_config = self.config.get("risk_detection", {})
    
    def detect_all(
        self, 
        documents: List[Document], 
        facts: ConsolidatedFacts
    ) -> Tuple[List[Gap], List[Conflict], List[Risk]]:
        """
        Detect gaps, conflicts, and risks.
        
        Args:
            documents: List of documents
            facts: Consolidated facts
        
        Returns:
            Tuple of (gaps, conflicts, risks)
        """
        gaps = self.detect_gaps(documents, facts)
        conflicts = self.detect_conflicts(documents, facts)
        risks = self.detect_risks(documents, facts)
        
        return gaps, conflicts, risks
    
    def detect_gaps(self, documents: List[Document], facts: ConsolidatedFacts) -> List[Gap]:
        """Identify gaps in documentation."""
        gaps = []
        gap_id = 1
        
        # Check for missing required documents
        required_docs = self.risk_config.get("gap_detection", {}).get("required_documents", [])
        doc_types_present = {doc.document_type.value for doc in documents}
        
        for req_doc in required_docs:
            if req_doc not in doc_types_present:
                gaps.append(Gap(
                    gap_id=f"GAP-{gap_id:03d}",
                    gap_type="Missing Document",
                    description=f"Required document '{req_doc}' is missing",
                    severity="High",
                    confidence=1.0,
                    required_item=req_doc,
                    evidence_references=[doc.document_id for doc in documents]
                ))
                gap_id += 1
        
        # Check for stale documents
        stale_threshold = self.risk_config.get("gap_detection", {}).get("stale_document_days", 90)
        if facts.incident_datetime:
            for doc in documents:
                days_old = (datetime.now() - doc.created_date).days
                if days_old > stale_threshold:
                    gaps.append(Gap(
                        gap_id=f"GAP-{gap_id:03d}",
                        gap_type="Stale Document",
                        description=f"Document '{doc.document_type.value}' is {days_old} days old (threshold: {stale_threshold} days)",
                        severity="Medium",
                        confidence=1.0,
                        required_item="Recent document",
                        evidence_references=[doc.document_id]
                    ))
                    gap_id += 1
        
        # Check for missing signatures
        for doc in documents:
            if doc.document_type.value in ["FNOL", "Claimant Statement"]:
                if "[signature]" not in doc.content.lower() and "signature" not in doc.content.lower():
                    gaps.append(Gap(
                        gap_id=f"GAP-{gap_id:03d}",
                        gap_type="Missing Signature",
                        description=f"Document '{doc.document_type.value}' appears to be missing signature",
                        severity="Medium",
                        confidence=0.8,
                        required_item="Signature",
                        evidence_references=[doc.document_id]
                    ))
                    gap_id += 1
        
        # Check for missing third party details (if applicable)
        all_content = " ".join([doc.content for doc in documents])
        if "third party" in all_content.lower() or "other vehicle" in all_content.lower():
            if not facts.registration_numbers or len(facts.registration_numbers) < 2:
                gaps.append(Gap(
                    gap_id=f"GAP-{gap_id:03d}",
                    gap_type="Missing Third Party Details",
                    description="Third party vehicle registration not provided",
                    severity="Medium",
                    confidence=0.7,
                    required_item="Third party registration",
                    evidence_references=[doc.document_id for doc in documents]
                ))
                gap_id += 1
        
        return gaps
    
    def detect_conflicts(self, documents: List[Document], facts: ConsolidatedFacts) -> List[Conflict]:
        """Identify conflicts in documentation."""
        conflicts = []
        conflict_id = 1
        
        # Check for date inconsistencies
        dates = []
        date_docs = []
        for doc in documents:
            date_matches = re.findall(r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})", doc.content)
            for date_str in date_matches:
                try:
                    date_obj = datetime.strptime(date_str, "%Y-%m-%d %H:%M")
                    dates.append((date_obj, doc.document_id))
                    date_docs.append(doc.document_id)
                except:
                    pass
        
        if len(dates) > 1:
            unique_dates = set([d[0].date() for d in dates])
            if len(unique_dates) > 1:
                conflicting_docs = list(set([d[1] for d in dates]))
                conflicts.append(Conflict(
                    conflict_id=f"CONF-{conflict_id:03d}",
                    conflict_type="Date Inconsistency",
                    description=f"Multiple different incident dates found across documents",
                    severity="High",
                    confidence=0.9,
                    conflicting_documents=conflicting_docs,
                    conflicting_values={doc_id: str(date[0]) for date, doc_id in dates},
                    evidence_references=conflicting_docs
                ))
                conflict_id += 1
        
        # Check for location inconsistencies
        locations = {}
        for doc in documents:
            loc_match = re.search(r"Location:\s*([^\n]+)", doc.content, re.IGNORECASE)
            if loc_match:
                loc = loc_match.group(1).strip()
                if doc.document_id not in locations:
                    locations[doc.document_id] = loc
        
        if len(set(locations.values())) > 1:
            conflicts.append(Conflict(
                conflict_id=f"CONF-{conflict_id:03d}",
                conflict_type="Location Inconsistency",
                description="Multiple different incident locations found across documents",
                severity="High",
                confidence=0.9,
                conflicting_documents=list(locations.keys()),
                conflicting_values=locations,
                evidence_references=list(locations.keys())
            ))
            conflict_id += 1
        
        # Check for registration inconsistencies
        registrations = {}
        for doc in documents:
            reg_matches = re.findall(r"Registration:\s*([A-Z0-9-]+)", doc.content, re.IGNORECASE)
            for reg in reg_matches:
                if doc.document_id not in registrations:
                    registrations[doc.document_id] = []
                registrations[doc.document_id].append(reg)
        
        # Check if same vehicle has different registrations
        all_regs = []
        for reg_list in registrations.values():
            all_regs.extend(reg_list)
        
        unique_regs = set([r.upper() for r in all_regs])
        if len(unique_regs) > 2:  # Allow for two vehicles
            conflicts.append(Conflict(
                conflict_id=f"CONF-{conflict_id:03d}",
                conflict_type="Registration Inconsistency",
                description="Multiple different vehicle registrations found that may conflict",
                severity="Medium",
                confidence=0.7,
                conflicting_documents=list(registrations.keys()),
                conflicting_values={doc_id: ", ".join(regs) for doc_id, regs in registrations.items()},
                evidence_references=list(registrations.keys())
            ))
            conflict_id += 1
        
        # Check for damage inconsistencies
        damage_mentions = {}
        for doc in documents:
            damage_keywords = ["bumper", "quarter panel", "headlight", "bonnet", "rear", "front"]
            found_damage = []
            for keyword in damage_keywords:
                if keyword.lower() in doc.content.lower():
                    found_damage.append(keyword)
            if found_damage:
                damage_mentions[doc.document_id] = found_damage
        
        if len(damage_mentions) > 1:
            all_damage = []
            for damage_list in damage_mentions.values():
                all_damage.extend(damage_list)
            
            # Check if damage descriptions are inconsistent
            if len(set(all_damage)) > len(max(damage_mentions.values(), key=len)):
                conflicts.append(Conflict(
                    conflict_id=f"CONF-{conflict_id:03d}",
                    conflict_type="Damage Description Inconsistency",
                    description="Damage descriptions vary significantly across documents",
                    severity="Medium",
                    confidence=0.6,
                    conflicting_documents=list(damage_mentions.keys()),
                    conflicting_values={doc_id: ", ".join(damage) for doc_id, damage in damage_mentions.items()},
                    evidence_references=list(damage_mentions.keys())
                ))
                conflict_id += 1
        
        return conflicts
    
    def detect_risks(self, documents: List[Document], facts: ConsolidatedFacts) -> List[Risk]:
        """Identify risk indicators."""
        risks = []
        risk_id = 1
        
        # Check for late FNOL
        fnol_docs = [d for d in documents if d.document_type.value == "FNOL"]
        if fnol_docs and facts.incident_datetime:
            fnol_doc = fnol_docs[0]
            fnol_delay = (fnol_doc.created_date - facts.incident_datetime).days
            
            late_threshold = self.risk_config.get("high_risk_indicators", {}).get("late_fnol_days", 7)
            if fnol_delay > late_threshold:
                risks.append(Risk(
                    risk_id=f"RISK-{risk_id:03d}",
                    risk_type="Late FNOL",
                    description=f"FNOL submitted {fnol_delay} days after incident (threshold: {late_threshold} days)",
                    severity="High",
                    confidence=1.0,
                    indicators=[f"FNOL delay: {fnol_delay} days"],
                    evidence_references=[fnol_doc.document_id]
                ))
                risk_id += 1
        
        # Check for missing police report
        police_docs = [d for d in documents if d.document_type.value == "Police Report"]
        if not police_docs and facts.incident_datetime:
            days_since_incident = (datetime.now() - facts.incident_datetime).days
            threshold = self.risk_config.get("high_risk_indicators", {}).get("missing_police_report_threshold_days", 10)
            
            if days_since_incident > threshold:
                risks.append(Risk(
                    risk_id=f"RISK-{risk_id:03d}",
                    risk_type="Missing Police Report",
                    description=f"Police report not received {days_since_incident} days after incident",
                    severity="High",
                    confidence=0.9,
                    indicators=[f"Days since incident: {days_since_incident}"],
                    evidence_references=[doc.document_id for doc in documents]
                ))
                risk_id += 1
        
        # Check for template-like statements
        statement_docs = [d for d in documents if "statement" in d.document_type.value.lower()]
        similarity_threshold = self.risk_config.get("high_risk_indicators", {}).get("statement_similarity_threshold", 0.85)
        
        for i, doc1 in enumerate(statement_docs):
            for doc2 in statement_docs[i+1:]:
                similarity = SequenceMatcher(None, doc1.content[:500], doc2.content[:500]).ratio()
                if similarity > similarity_threshold:
                    risks.append(Risk(
                        risk_id=f"RISK-{risk_id:03d}",
                        risk_type="Template-like Statement",
                        description=f"Statements show high similarity ({similarity:.2f}), may be template-based",
                        severity="Medium",
                        confidence=0.8,
                        indicators=[f"Similarity: {similarity:.2f}"],
                        evidence_references=[doc1.document_id, doc2.document_id]
                    ))
                    risk_id += 1
                    break
        
        # Check for repair quote anomalies
        repair_docs = [d for d in documents if "repair" in d.document_type.value.lower()]
        for doc in repair_docs:
            # Check for unusually high amounts
            amount_matches = re.findall(r"\$([0-9,]+\.?[0-9]*)", doc.content)
            if amount_matches:
                amounts = [float(a.replace(",", "")) for a in amount_matches]
                max_amount = max(amounts) if amounts else 0
                
                if max_amount > 15000:  # Threshold for high repair costs
                    risks.append(Risk(
                        risk_id=f"RISK-{risk_id:03d}",
                        risk_type="High Repair Cost",
                        description=f"Repair quote amount (${max_amount:,.2f}) is unusually high",
                        severity="Medium",
                        confidence=0.7,
                        indicators=[f"Amount: ${max_amount:,.2f}"],
                        evidence_references=[doc.document_id]
                    ))
                    risk_id += 1
        
        return risks
