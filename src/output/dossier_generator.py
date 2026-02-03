"""
Dossier generation module (FR-7).
"""
from datetime import datetime
from typing import Dict, Any
import os

from src.models import ClaimDossier, Document, ConsolidatedFacts, ReadinessIndex, Gap, Conflict, Risk, Recommendation, LiabilityAssessment
from src.output.claimcenter_html_generator import ClaimCenterHTMLGenerator


class DossierGenerator:
    """Generates consolidated claim dossiers."""
    
    def __init__(self, output_format: str = "markdown"):
        self.output_format = output_format
        self.html_generator = ClaimCenterHTMLGenerator() if output_format == "html" else None
    
    def generate_dossier(
        self,
        claim_id: str,
        documents: list[Document],
        facts: ConsolidatedFacts,
        readiness_index: ReadinessIndex,
        liability_assessment: LiabilityAssessment = None,
        gaps: list[Gap] = None,
        conflicts: list[Conflict] = None,
        risks: list[Risk] = None,
        recommendations: list[Recommendation] = None,
        document_summaries: Dict[str, str] = None
    ) -> ClaimDossier:
        """
        Generate complete claim dossier.
        
        Args:
            claim_id: Claim ID
            documents: List of documents
            facts: Consolidated facts
            readiness_index: Readiness index
            gaps: List of gaps
            conflicts: List of conflicts
            risks: List of risks
            recommendations: List of recommendations
            document_summaries: Document summaries
        
        Returns:
            ClaimDossier object
        """
        # Generate executive summary
        executive_summary = self._generate_executive_summary(
            claim_id, readiness_index, gaps, conflicts, risks, recommendations
        )
        
        # Create dossier
        dossier = ClaimDossier(
            claim_id=claim_id,
            generated_date=datetime.now(),
            executive_summary=executive_summary,
            readiness_index=readiness_index,
            consolidated_facts=facts,
            liability_assessment=liability_assessment,
            gaps=gaps or [],
            conflicts=conflicts or [],
            risks=risks or [],
            recommendations=recommendations or [],
            scoring_dashboard=readiness_index.breakdown,
            master_timeline=facts.master_timeline,
            document_summaries=document_summaries or {},
            appendix={
                "total_documents": len(documents),
                "document_types": list(set([d.document_type.value for d in documents])),
                "processing_timestamp": datetime.now().isoformat(),
                "similar_claims": self._get_similar_claims_stub(liability_assessment),
            }
        )
        
        return dossier
    
    def _get_similar_claims_stub(self, liability_assessment: LiabilityAssessment = None) -> list:
        """Stub for similar-claims comparison. When claim history is connected, replace with real data."""
        if not liability_assessment:
            return []
        incident_type = (liability_assessment.incident_type or "similar incident").lower()
        return [
            {
                "count": 3,
                "outcome": liability_assessment.recommended_liability,
                "reason": f"same {incident_type} type",
            }
        ]
    
    def export_dossier(self, dossier: ClaimDossier, output_path: str):
        """Export dossier to file."""
        if self.output_format == "markdown":
            self._export_markdown(dossier, output_path)
        elif self.output_format == "html":
            self._export_html(dossier, output_path)
        else:
            raise ValueError(f"Unsupported output format: {self.output_format}")
    
    def _export_html(self, dossier: ClaimDossier, output_path: str):
        """Export dossier as HTML."""
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
        except (OSError, PermissionError):
            pass  # Read-only filesystem on serverless platforms
        html_content = self.html_generator.generate_html(dossier)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    def _generate_executive_summary(
        self,
        claim_id: str,
        readiness_index: ReadinessIndex,
        gaps: list[Gap],
        conflicts: list[Conflict],
        risks: list[Risk],
        recommendations: list[Recommendation]
    ) -> str:
        """Generate executive summary."""
        summary = f"""
# Executive Summary - Claim {claim_id}

## Readiness Assessment
**Overall Readiness Index: {readiness_index.overall_score:.1f}/100**
**Confidence Level: {readiness_index.confidence_level}**

### Score Breakdown:
- Existence Score: {readiness_index.existence_score:.1f}/100
- Completeness Score: {readiness_index.completeness_score:.1f}/100
- Quality Score: {readiness_index.quality_score:.1f}/100

## Key Findings
- **Gaps Identified:** {len(gaps)} ({len([g for g in gaps if g.severity == 'High'])} High severity)
- **Conflicts Detected:** {len(conflicts)} ({len([c for c in conflicts if c.severity == 'High'])} High severity)
- **Risks Flagged:** {len(risks)} ({len([r for r in risks if r.severity == 'High'])} High severity)
- **Recommendations:** {len(recommendations)} ({len([r for r in recommendations if r.priority == 'High'])} High priority)

## Decision Readiness
Based on the analysis, this claim has a **{readiness_index.confidence_level.lower()}** level of decision readiness. 
{'The claim documentation is comprehensive and ready for assessment.' if readiness_index.confidence_level == 'High' else 'Additional information or clarification may be required before final assessment.' if readiness_index.confidence_level == 'Medium' else 'Significant gaps or issues must be addressed before proceeding with assessment.'}
        """.strip()
        
        return summary
    
    def _export_markdown(self, dossier: ClaimDossier, output_path: str):
        """Export dossier as Markdown."""
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
        except (OSError, PermissionError):
            pass  # Read-only filesystem on serverless platforms
        
        content = f"""# LiabilityIQ Claim Dossier

**Claim ID:** {dossier.claim_id}  
**Generated:** {dossier.generated_date.strftime('%Y-%m-%d %H:%M:%S')}

---

{dossier.executive_summary}

---

## 1. Readiness Index & Scoring Dashboard

### Overall Scores
- **Overall Readiness:** {dossier.readiness_index.overall_score:.1f}/100
- **Confidence Level:** {dossier.readiness_index.confidence_level}
- **Existence:** {dossier.readiness_index.existence_score:.1f}/100
- **Completeness:** {dossier.readiness_index.completeness_score:.1f}/100
- **Quality:** {dossier.readiness_index.quality_score:.1f}/100

### Requirement-by-Requirement Scoring

"""
        
        for score in dossier.scoring_dashboard:
            content += f"""
#### {score.requirement_name} ({score.requirement_id})
- **Existence:** {score.existence_score:.2f}
- **Completeness:** {score.completeness_score:.2f}
- **Quality:** {score.quality_score:.2f}
- **Overall:** {score.overall_score:.2f}
- **Rationale:** {score.rationale}

**Rule Hits:**
{chr(10).join([f"- {hit}" for hit in score.rule_hits[:5]])}

**Rule Misses:**
{chr(10).join([f"- {miss}" for miss in score.rule_misses[:5]])}

"""
        
        content += f"""
---

## 2. Master Timeline

"""
        
        for event in dossier.master_timeline:
            content += f"- **{event.timestamp.strftime('%Y-%m-%d %H:%M')}** - {event.event_type}: {event.description}  \n  *Source: {event.source_document}*\n\n"
        
        content += f"""
---

## 3. Consolidated Facts

### Claimants
{chr(10).join([f"- {c.value}" for c in dossier.consolidated_facts.claimants])}

### Drivers
{chr(10).join([f"- {d.value}" for d in dossier.consolidated_facts.drivers])}

### Vehicles
{chr(10).join([f"- {v.value}" for v in dossier.consolidated_facts.vehicles])}

### Incident Details
- **Date/Time:** {dossier.consolidated_facts.incident_datetime.strftime('%Y-%m-%d %H:%M') if dossier.consolidated_facts.incident_datetime else 'Not available'}
- **Location:** {dossier.consolidated_facts.incident_location or 'Not available'}
- **Police Event Number:** {dossier.consolidated_facts.police_event_number or 'Not available'}
- **Policy Number:** {dossier.consolidated_facts.policy_number or 'Not available'}

### Damage Areas
{chr(10).join([f"- {area}" for area in dossier.consolidated_facts.damage_areas])}

### Witnesses
{chr(10).join([f"- {witness}" for witness in dossier.consolidated_facts.witness_names]) if dossier.consolidated_facts.witness_names else '- None identified'}

### Registration Numbers
{chr(10).join([f"- {reg}" for reg in dossier.consolidated_facts.registration_numbers])}

---

## 4. Gaps Identified

"""
        
        if dossier.gaps:
            for gap in dossier.gaps:
                content += f"""
### {gap.gap_id} - {gap.gap_type}
- **Severity:** {gap.severity}
- **Confidence:** {gap.confidence:.2f}
- **Description:** {gap.description}
- **Required Item:** {gap.required_item}
- **Evidence References:** {', '.join(gap.evidence_references[:3])}

"""
        else:
            content += "*No gaps identified.*\n\n"
        
        content += f"""
---

## 5. Conflicts Detected

"""
        
        if dossier.conflicts:
            for conflict in dossier.conflicts:
                content += f"""
### {conflict.conflict_id} - {conflict.conflict_type}
- **Severity:** {conflict.severity}
- **Confidence:** {conflict.confidence:.2f}
- **Description:** {conflict.description}
- **Conflicting Documents:** {', '.join(conflict.conflicting_documents[:3])}
- **Conflicting Values:**
{chr(10).join([f"  - {doc_id}: {value}" for doc_id, value in list(conflict.conflicting_values.items())[:3]])}

"""
        else:
            content += "*No conflicts detected.*\n\n"
        
        content += f"""
---

## 6. Risks Flagged

"""
        
        if dossier.risks:
            for risk in dossier.risks:
                content += f"""
### {risk.risk_id} - {risk.risk_type}
- **Severity:** {risk.severity}
- **Confidence:** {risk.confidence:.2f}
- **Description:** {risk.description}
- **Indicators:**
{chr(10).join([f"  - {indicator}" for indicator in risk.indicators])}
- **Evidence References:** {', '.join(risk.evidence_references[:3])}

"""
        else:
            content += "*No risks flagged.*\n\n"
        
        content += f"""
---

## 7. Recommended Next Steps

"""
        
        if dossier.recommendations:
            for rec in dossier.recommendations:
                content += f"""
### {rec.recommendation_id} - {rec.action}
- **Priority:** {rec.priority}
- **Description:** {rec.description}
- **Rationale:** {rec.rationale}
"""
                if rec.templated_outreach:
                    content += f"""
- **Templated Outreach:**
```
{rec.templated_outreach}
```
"""
                content += "\n"
        else:
            content += "*No recommendations at this time.*\n\n"
        
        content += f"""
---

## 8. Document Summaries

"""
        
        for doc_id, summary in dossier.document_summaries.items():
            content += f"""
### {doc_id}
{summary}

"""
        
        content += f"""
---

## 9. Appendix

- **Total Documents Processed:** {dossier.appendix.get('total_documents', 0)}
- **Document Types:** {', '.join(dossier.appendix.get('document_types', []))}
- **Processing Timestamp:** {dossier.appendix.get('processing_timestamp', 'N/A')}

---
*Generated by LiabilityIQ MVP*
"""
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
