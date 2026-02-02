"""
Data models for LiabilityIQ system.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """Document type taxonomy."""
    FNOL = "FNOL"
    CLAIMANT_STATEMENT = "Claimant Statement"
    INSURED_STATEMENT = "Insured Statement"
    POLICE_REPORT = "Police Report"
    REPAIR_QUOTE = "Repair Quote"
    REPAIR_INVOICE = "Repair Invoice"
    PHOTO = "Photo"
    CORRESPONDENCE_EMAIL = "Correspondence - Email"
    CORRESPONDENCE_SMS = "Correspondence - SMS"
    CALL_TRANSCRIPT = "Call Transcript"
    BROKER_SUBMISSION = "Broker Submission"
    THIRD_PARTY_STATEMENT = "Third Party Statement"
    MEDICAL_REPORT = "Medical Report"
    TELEMATICS = "Telematics"


class DocumentStatus(str, Enum):
    """Document status."""
    PENDING = "Pending"
    PROCESSED = "Processed"
    ERROR = "Error"


class Document(BaseModel):
    """Represents a claim document."""
    document_id: str
    claim_id: str
    document_type: DocumentType
    title: str
    content: str  # Extracted text content
    metadata: Dict[str, Any] = Field(default_factory=dict)
    source: str
    author: Optional[str] = None
    created_date: datetime
    received_date: datetime
    page_count: int = 1
    checksum: Optional[str] = None
    status: DocumentStatus = DocumentStatus.PENDING
    classification_confidence: float = 1.0
    file_path: Optional[str] = None


class Entity(BaseModel):
    """Extracted entity from documents."""
    entity_type: str  # e.g., "Person", "Vehicle", "Location", "Date"
    value: str
    confidence: float
    source_documents: List[str]
    source_paragraphs: List[str]


class TimelineEvent(BaseModel):
    """Timeline event."""
    event_id: str
    event_type: str
    description: str
    timestamp: datetime
    source_document: str
    source_reference: str


class Gap(BaseModel):
    """Identified gap in documentation."""
    gap_id: str
    gap_type: str
    description: str
    severity: str  # "High", "Medium", "Low"
    confidence: float
    required_item: str
    evidence_references: List[str]


class Conflict(BaseModel):
    """Identified conflict in documentation."""
    conflict_id: str
    conflict_type: str
    description: str
    severity: str
    confidence: float
    conflicting_documents: List[str]
    conflicting_values: Dict[str, str]
    evidence_references: List[str]


class Risk(BaseModel):
    """Identified risk indicator."""
    risk_id: str
    risk_type: str
    description: str
    severity: str
    confidence: float
    indicators: List[str]
    evidence_references: List[str]


class Recommendation(BaseModel):
    """Recommended next step."""
    recommendation_id: str
    action: str
    description: str
    priority: str  # "High", "Medium", "Low"
    rationale: str
    templated_outreach: Optional[str] = None
    related_gaps: List[str] = Field(default_factory=list)
    related_risks: List[str] = Field(default_factory=list)
    related_conflicts: List[str] = Field(default_factory=list)


class ScoringResult(BaseModel):
    """Scoring result for a requirement."""
    requirement_id: str
    requirement_name: str
    existence_score: float  # 0-1
    completeness_score: float  # 0-1
    quality_score: float  # 0-1
    overall_score: float  # 0-1
    rationale: str
    rule_hits: List[str]
    rule_misses: List[str]


class ReadinessIndex(BaseModel):
    """Overall readiness index."""
    overall_score: float  # 0-100
    confidence_level: str  # "High", "Medium", "Low"
    existence_score: float
    completeness_score: float
    quality_score: float
    breakdown: List[ScoringResult]


class ConsolidatedFacts(BaseModel):
    """Consolidated facts extracted from all documents."""
    claim_id: str
    claimants: List[Entity]
    drivers: List[Entity]
    vehicles: List[Entity]
    incident_datetime: Optional[datetime] = None
    incident_location: Optional[str] = None
    damage_areas: List[str]
    witness_names: List[str]
    police_event_number: Optional[str] = None
    policy_number: Optional[str] = None
    registration_numbers: List[str]
    master_timeline: List[TimelineEvent]
    fact_mapping: Dict[str, List[str]]  # fact -> [document_id:paragraph]


class LiabilityFactor(BaseModel):
    """A factor that influences liability determination."""
    factor_type: str  # e.g., "Right of Way", "Traffic Violation", "Contributory Negligence"
    description: str
    supports_party: str  # "Claimant", "Third Party", "Both", "Unclear"
    confidence: float  # 0-1
    evidence_references: List[str]


class LiabilityAssessment(BaseModel):
    """Preliminary liability assessment and recommendation."""
    recommended_liability: str  # "Claimant at Fault", "Third Party at Fault", "Shared Liability", "Insufficient Information"
    confidence_level: str  # "High", "Medium", "Low"
    confidence_score: float  # 0-100
    liability_percentage: Optional[Dict[str, float]] = None  # e.g., {"Claimant": 70, "Third Party": 30}
    incident_type: Optional[str] = None
    key_factors: List[LiabilityFactor]
    supporting_evidence: List[str]  # Detailed evidence showing what each party did that supports the recommendation
    contradicting_evidence: List[str]  # Evidence that contradicts the recommendation
    missing_information: List[str]  # Information that would help determine liability
    assessment_rationale: str  # Explanation of the assessment
    consultant_guidance: str  # Guidance for the consultant on how to use this assessment
    disclaimer: str = "This is a PRELIMINARY automated assessment based on available documentation. It is intended to assist the Claims Consultant and should not be considered a final liability determination. The consultant must review all evidence and apply professional judgment."


class ClaimDossier(BaseModel):
    """Complete claim dossier."""
    claim_id: str
    generated_date: datetime
    executive_summary: str
    readiness_index: ReadinessIndex
    consolidated_facts: ConsolidatedFacts
    liability_assessment: Optional[LiabilityAssessment] = None
    gaps: List[Gap]
    conflicts: List[Conflict]
    risks: List[Risk]
    recommendations: List[Recommendation]
    scoring_dashboard: List[ScoringResult]
    master_timeline: List[TimelineEvent]
    document_summaries: Dict[str, str]  # document_id -> summary
    appendix: Dict[str, Any] = Field(default_factory=dict)
