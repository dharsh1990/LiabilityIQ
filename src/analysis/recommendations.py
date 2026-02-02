"""
Recommendations and next steps module (FR-6).
"""
from typing import List, Dict, Any
from datetime import datetime

from src.models import Gap, Conflict, Risk, Recommendation, ReadinessIndex


class RecommendationGenerator:
    """Generates actionable recommendations and next steps."""
    
    def __init__(self):
        self.action_catalogue = self._load_action_catalogue()
    
    def generate_recommendations(
        self,
        gaps: List[Gap],
        conflicts: List[Conflict],
        risks: List[Risk],
        readiness_index: ReadinessIndex
    ) -> List[Recommendation]:
        """
        Generate recommendations based on gaps, conflicts, and risks.
        
        Args:
            gaps: List of gaps
            conflicts: List of conflicts
            risks: List of risks
            readiness_index: Readiness index
        
        Returns:
            List of recommendations
        """
        recommendations = []
        rec_id = 1
        
        # Generate recommendations from gaps
        for gap in gaps:
            if gap.severity == "High":
                rec = self._create_gap_recommendation(gap, rec_id)
                recommendations.append(rec)
                rec_id += 1
        
        # Generate recommendations from conflicts
        for conflict in conflicts:
            if conflict.severity == "High":
                rec = self._create_conflict_recommendation(conflict, rec_id)
                recommendations.append(rec)
                rec_id += 1
        
        # Generate recommendations from risks
        for risk in risks:
            if risk.severity == "High":
                rec = self._create_risk_recommendation(risk, rec_id)
                recommendations.append(rec)
                rec_id += 1
        
        # Generate recommendations based on readiness index
        if readiness_index.confidence_level == "Low":
            rec = Recommendation(
                recommendation_id=f"REC-{rec_id:03d}",
                action="Review Overall Documentation",
                description="Overall readiness index is low. Comprehensive review of all documentation required before proceeding.",
                priority="High",
                rationale=f"Readiness index: {readiness_index.overall_score:.1f}/100",
                templated_outreach=None
            )
            recommendations.append(rec)
            rec_id += 1
        
        # Sort by priority
        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        recommendations.sort(key=lambda x: priority_order.get(x.priority, 3))
        
        return recommendations
    
    def _create_gap_recommendation(self, gap: Gap, rec_id: int) -> Recommendation:
        """Create recommendation from a gap."""
        action_templates = {
            "Missing Document": f"Request missing document: {gap.required_item}",
            "Stale Document": f"Request updated version of stale document",
            "Missing Signature": f"Obtain signature for {gap.required_item}",
            "Missing Third Party Details": "Request third party vehicle registration and contact details",
        }
        
        action = action_templates.get(gap.gap_type, f"Address gap: {gap.gap_type}")
        
        outreach = None
        if "Missing Document" in gap.gap_type:
            outreach = f"Dear [Name],\n\nWe require the following document to process your claim: {gap.required_item}.\n\nPlease provide this document at your earliest convenience.\n\nThank you."
        
        return Recommendation(
            recommendation_id=f"REC-{rec_id:03d}",
            action=action,
            description=gap.description,
            priority=gap.severity,
            rationale=f"Gap identified: {gap.gap_type}",
            templated_outreach=outreach,
            related_gaps=[gap.gap_id]
        )
    
    def _create_conflict_recommendation(self, conflict: Conflict, rec_id: int) -> Recommendation:
        """Create recommendation from a conflict."""
        action = f"Resolve {conflict.conflict_type.lower()}"
        
        description = f"{conflict.description}. Review conflicting documents to determine correct information."
        
        outreach = None
        if "Date" in conflict.conflict_type:
            outreach = "Dear [Name],\n\nWe have identified inconsistencies in the incident date across your claim documents. Please confirm the correct date and time of the incident.\n\nThank you."
        elif "Location" in conflict.conflict_type:
            outreach = "Dear [Name],\n\nWe have identified inconsistencies in the incident location. Please confirm the exact address where the incident occurred.\n\nThank you."
        
        return Recommendation(
            recommendation_id=f"REC-{rec_id:03d}",
            action=action,
            description=description,
            priority=conflict.severity,
            rationale=f"Conflict detected: {conflict.conflict_type}",
            templated_outreach=outreach,
            related_conflicts=[conflict.conflict_id]
        )
    
    def _create_risk_recommendation(self, risk: Risk, rec_id: int) -> Recommendation:
        """Create recommendation from a risk."""
        action_templates = {
            "Late FNOL": "Investigate reason for late FNOL submission",
            "Missing Police Report": "Follow up on police report - request event number",
            "Template-like Statement": "Verify statement authenticity - may require additional investigation",
            "High Repair Cost": "Review repair quote for reasonableness - consider second opinion",
        }
        
        action = action_templates.get(risk.risk_type, f"Address risk: {risk.risk_type}")
        
        outreach = None
        if "Missing Police Report" in risk.risk_type:
            outreach = "Dear [Name],\n\nWe require the police report event number for your claim. Please provide this information if available.\n\nThank you."
        
        return Recommendation(
            recommendation_id=f"REC-{rec_id:03d}",
            action=action,
            description=risk.description,
            priority=risk.severity,
            rationale=f"Risk indicator: {risk.risk_type}",
            templated_outreach=outreach,
            related_risks=[risk.risk_id]
        )
    
    def _load_action_catalogue(self) -> Dict[str, Any]:
        """Load action catalogue (simplified for MVP)."""
        return {
            "missing_document": "Request missing document",
            "stale_document": "Request updated document",
            "missing_signature": "Obtain signature",
            "date_conflict": "Resolve date inconsistency",
            "location_conflict": "Resolve location inconsistency",
            "late_fnol": "Investigate late submission",
            "missing_police_report": "Follow up police report",
        }
