"""
Sophisticated liability analysis module for assessing fault and proposing liability determinations.
Handles complex scenarios including multiple parties, contributory negligence, and Australian road rules.
"""
import re
from typing import List, Dict, Optional, Tuple, Set
from datetime import datetime
from dataclasses import dataclass

from src.models import Document, ConsolidatedFacts, LiabilityAssessment, LiabilityFactor, Gap, Conflict, Risk


@dataclass
class Party:
    """Represents a party involved in the incident."""
    name: str
    role: str  # "Claimant", "Third Party", "Witness", "Passenger"
    vehicle_registration: Optional[str] = None
    driver_license: Optional[str] = None
    statement_available: bool = False
    statement_consistency: float = 1.0  # 0-1, how consistent their statements are
    credibility_indicators: List[str] = None
    damage_to_vehicle: List[str] = None
    
    def __post_init__(self):
        if self.credibility_indicators is None:
            self.credibility_indicators = []
        if self.damage_to_vehicle is None:
            self.damage_to_vehicle = []


@dataclass
class IncidentDetails:
    """Detailed incident information."""
    incident_type: str
    location_type: str  # "Intersection", "Roundabout", "Highway", "Residential", "Parking"
    traffic_control: Optional[str] = None  # "Traffic Lights", "Stop Sign", "Give Way", "None"
    road_conditions: Optional[str] = None  # "Dry", "Wet", "Slippery", "Poor visibility"
    weather: Optional[str] = None  # "Clear", "Rain", "Fog", "Dark"
    time_of_day: Optional[str] = None  # "Daylight", "Dusk", "Night"
    speed_limit: Optional[int] = None
    impact_points: List[str] = None  # Damage locations indicating impact angle
    
    def __post_init__(self):
        if self.impact_points is None:
            self.impact_points = []


class LiabilityAnalyzer:
    """Sophisticated analyzer for complex liability determinations."""
    
    # Australian Road Rules - Complex liability scenarios
    AUSTRALIAN_ROAD_RULES = {
        "roundabout": {
            "rule": "Vehicle already in roundabout has right of way over entering vehicles",
            "exceptions": ["Emergency vehicles", "Large vehicles requiring space"],
            "complexity": "High - Requires determining entry sequence and position"
        },
        "give_way": {
            "rule": "Vehicle at give way sign must yield to traffic on main road",
            "exceptions": ["Emergency vehicles", "Police direction"],
            "complexity": "Medium - Requires verifying sign placement and visibility"
        },
        "traffic_lights": {
            "rule": "Red light violation is prima facie evidence of fault",
            "exceptions": ["Amber light timing disputes", "Malfunctioning lights"],
            "complexity": "Medium - May require traffic camera evidence"
        },
        "rear_end": {
            "rule": "Following driver presumed at fault unless lead driver contributed",
            "exceptions": ["Sudden braking without cause", "Reversing", "Multiple vehicle chain"],
            "complexity": "Medium - Contributory negligence possible"
        },
        "parked_vehicle": {
            "rule": "Parked vehicle generally not at fault unless illegally parked",
            "exceptions": ["Illegal parking", "Unattended vehicle rolling", "Door opening"],
            "complexity": "Low to Medium - Depends on parking legality"
        },
        "animal_strike": {
            "rule": "Generally no-fault unless driver negligence (excessive speed, inattention)",
            "exceptions": ["Excessive speed", "Failure to brake", "Avoidable collision"],
            "complexity": "High - Requires assessing driver actions and road conditions"
        },
        "intersection": {
            "rule": "Right of way determined by traffic control and road positioning",
            "exceptions": ["Multiple factors", "Contributory negligence", "Uncontrolled intersection"],
            "complexity": "Very High - Multiple factors to consider"
        }
    }
    
    # Contributory negligence factors
    CONTRIBUTORY_NEGLIGENCE_FACTORS = {
        "excessive_speed": {"weight": 0.3, "description": "Driving above speed limit or too fast for conditions"},
        "failure_to_observe": {"weight": 0.25, "description": "Failure to keep proper lookout"},
        "distraction": {"weight": 0.2, "description": "Driver distraction (phone, etc.)"},
        "alcohol_drugs": {"weight": 0.4, "description": "Driving under influence"},
        "fatigue": {"weight": 0.15, "description": "Driver fatigue"},
        "vehicle_defect": {"weight": 0.1, "description": "Vehicle defect contributing to incident"},
        "improper_lane": {"weight": 0.2, "description": "Driving in wrong lane or position"},
        "illegal_maneuver": {"weight": 0.3, "description": "Illegal turn, U-turn, or lane change"},
        "following_too_closely": {"weight": 0.25, "description": "Insufficient following distance"},
        "failure_to_signal": {"weight": 0.15, "description": "Failure to indicate intention"}
    }
    
    def analyze_liability(
        self,
        documents: List[Document],
        consolidated_facts: ConsolidatedFacts,
        gaps: List[Gap],
        conflicts: List[Conflict],
        risks: List[Risk]
    ) -> LiabilityAssessment:
        """
        Comprehensive liability analysis considering multiple parties and complex factors.
        
        Args:
            documents: List of claim documents
            consolidated_facts: Consolidated facts from documents
            gaps: Identified gaps
            conflicts: Identified conflicts
            risks: Identified risks
        
        Returns:
            LiabilityAssessment with detailed recommendation and rationale
        """
        # Step 1: Identify all parties involved
        parties = self._identify_parties(documents, consolidated_facts)
        
        # Step 2: Extract detailed incident information
        incident_details = self._extract_incident_details(documents, consolidated_facts)
        
        # Step 3: Analyze party statements for consistency and credibility
        party_analysis = self._analyze_party_statements(documents, parties)
        
        # Step 4: Extract comprehensive liability factors
        factors = self._extract_comprehensive_factors(
            documents, consolidated_facts, incident_details, parties, party_analysis
        )
        
        # Step 5: Apply Australian road rules and legal principles
        legal_analysis = self._apply_legal_principles(incident_details, factors, parties)
        
        # Step 6: Assess contributory negligence
        contributory_negligence = self._assess_contributory_negligence(
            documents, parties, incident_details, factors
        )
        
        # Step 7: Determine primary liability with complexity
        liability_result = self._determine_complex_liability(
            factors, incident_details, parties, legal_analysis, 
            contributory_negligence, gaps, conflicts
        )
        
        # Step 8: Identify supporting and contradicting evidence
        supporting_evidence = self._identify_detailed_evidence(
            documents, liability_result, factors, parties, legal_analysis
        )
        contradicting_evidence = self._identify_contradicting_evidence(
            documents, liability_result, factors, parties
        )
        
        # Step 9: Identify missing critical information
        missing_info = self._identify_critical_missing_info(
            documents, gaps, conflicts, consolidated_facts, 
            incident_details, parties
        )
        
        # Step 10: Calculate sophisticated confidence score
        confidence_score, confidence_level = self._calculate_sophisticated_confidence(
            factors, gaps, conflicts, consolidated_facts, parties, 
            incident_details, legal_analysis
        )
        
        # Step 11: Generate comprehensive rationale
        rationale = self._generate_comprehensive_rationale(
            liability_result, factors, incident_details, parties,
            legal_analysis, contributory_negligence, confidence_level
        )
        
        # Step 12: Generate detailed consultant guidance
        guidance = self._generate_detailed_consultant_guidance(
            liability_result, missing_info, confidence_level, parties,
            incident_details, contributory_negligence
        )
        
        return LiabilityAssessment(
            recommended_liability=liability_result["liability"],
            confidence_level=confidence_level,
            confidence_score=confidence_score,
            liability_percentage=liability_result.get("percentage"),
            incident_type=incident_details.incident_type,
            key_factors=factors,
            supporting_evidence=supporting_evidence,
            contradicting_evidence=contradicting_evidence,
            missing_information=missing_info,
            assessment_rationale=rationale,
            consultant_guidance=guidance
        )
    
    def _identify_parties(self, documents: List[Document], facts: ConsolidatedFacts) -> List[Party]:
        """Identify all parties involved in the incident."""
        parties = []
        content_combined = " ".join([doc.content for doc in documents])
        
        # Identify claimant
        for claimant in facts.claimants:
            # Find claimant's vehicle and details
            vehicle_reg = None
            driver_license = None
            statement_available = any(
                "claimant" in doc.document_type.value.lower() and 
                "statement" in doc.document_type.value.lower()
                for doc in documents
            )
            
            # Extract vehicle registration for claimant
            for reg in facts.registration_numbers:
                if reg in content_combined:
                    vehicle_reg = reg
                    break
            
            parties.append(Party(
                name=claimant.value,
                role="Claimant",
                vehicle_registration=vehicle_reg,
                statement_available=statement_available
            ))
        
        # Identify third party/other drivers
        for driver in facts.drivers:
            if driver.value not in [p.name for p in parties]:
                # Check if this is a third party
                is_third_party = any(
                    "third party" in doc.content.lower() and driver.value.lower() in doc.content.lower()
                    for doc in documents
                )
                
                vehicle_reg = None
                for reg in facts.registration_numbers:
                    if reg in content_combined and driver.value in content_combined:
                        vehicle_reg = reg
                        break
                
                statement_available = any(
                    "third party" in doc.document_type.value.lower() and
                    driver.value.lower() in doc.content.lower()
                    for doc in documents
                )
                
                parties.append(Party(
                    name=driver.value,
                    role="Third Party" if is_third_party else "Other Driver",
                    vehicle_registration=vehicle_reg,
                    statement_available=statement_available
                ))
        
        # Identify witnesses
        for witness_name in facts.witness_names:
            parties.append(Party(
                name=witness_name,
                role="Witness"
            ))
        
        return parties
    
    def _extract_incident_details(
        self, documents: List[Document], facts: ConsolidatedFacts
    ) -> IncidentDetails:
        """Extract detailed incident information."""
        content_combined = " ".join([doc.content.lower() for doc in documents])
        
        # Determine incident type
        incident_type = "Unknown"
        for doc in documents:
            if doc.document_type.value == "FNOL":
                type_match = re.search(r"Type:\s*([^\n]+)", doc.content, re.IGNORECASE)
                if type_match:
                    incident_type = type_match.group(1).strip()
                    break
        
        # Determine location type
        location_type = "Unknown"
        if "roundabout" in content_combined:
            location_type = "Roundabout"
        elif "intersection" in content_combined:
            location_type = "Intersection"
        elif "highway" in content_combined or "freeway" in content_combined:
            location_type = "Highway"
        elif "parking" in content_combined or "car park" in content_combined:
            location_type = "Parking"
        elif "residential" in content_combined or "street" in content_combined:
            location_type = "Residential"
        
        # Determine traffic control
        traffic_control = None
        if "traffic light" in content_combined or "red light" in content_combined:
            traffic_control = "Traffic Lights"
        elif "stop sign" in content_combined:
            traffic_control = "Stop Sign"
        elif "give way" in content_combined or "yield" in content_combined:
            traffic_control = "Give Way"
        
        # Extract road and weather conditions
        road_conditions = None
        weather = None
        for doc in documents:
            if doc.document_type.value == "Police Report":
                road_match = re.search(r"Road (?:Surface|Conditions?):\s*([^\n]+)", doc.content, re.IGNORECASE)
                if road_match:
                    road_conditions = road_match.group(1).strip()
                
                weather_match = re.search(r"Weather (?:Conditions?):\s*([^\n]+)", doc.content, re.IGNORECASE)
                if weather_match:
                    weather = weather_match.group(1).strip()
                break
        
        # Determine time of day
        time_of_day = None
        if facts.incident_datetime:
            hour = facts.incident_datetime.hour
            if 6 <= hour < 18:
                time_of_day = "Daylight"
            elif 18 <= hour < 20:
                time_of_day = "Dusk"
            else:
                time_of_day = "Night"
        
        # Extract damage/impact points
        impact_points = []
        damage_keywords = ["front", "rear", "side", "driver side", "passenger side", "front bumper", "rear bumper"]
        for keyword in damage_keywords:
            if keyword in content_combined:
                impact_points.append(keyword.title())
        
        return IncidentDetails(
            incident_type=incident_type,
            location_type=location_type,
            traffic_control=traffic_control,
            road_conditions=road_conditions,
            weather=weather,
            time_of_day=time_of_day,
            impact_points=impact_points
        )
    
    def _analyze_party_statements(
        self, documents: List[Document], parties: List[Party]
    ) -> Dict[str, Dict]:
        """Analyze statements for consistency and credibility."""
        analysis = {}
        
        for party in parties:
            if not party.statement_available:
                continue
            
            # Find party's statements
            party_statements = [
                doc for doc in documents
                if party.name.lower() in doc.content.lower() and
                "statement" in doc.document_type.value.lower()
            ]
            
            if not party_statements:
                continue
            
            # Check consistency across statements
            consistency_score = 1.0
            key_facts = {}
            
            for stmt in party_statements:
                # Extract key facts from statement
                date_match = re.search(r"incident date[:\s]+([^\n]+)", stmt.content, re.IGNORECASE)
                location_match = re.search(r"location[:\s]+([^\n]+)", stmt.content, re.IGNORECASE)
                
                if date_match:
                    fact_key = "incident_date"
                    fact_value = date_match.group(1).strip()
                    if fact_key in key_facts and key_facts[fact_key] != fact_value:
                        consistency_score -= 0.2
                    key_facts[fact_key] = fact_value
                
                if location_match:
                    fact_key = "location"
                    fact_value = location_match.group(1).strip()
                    if fact_key in key_facts and key_facts[fact_key] != fact_value:
                        consistency_score -= 0.2
                    key_facts[fact_key] = fact_value
            
            # Check for credibility indicators
            credibility_indicators = []
            for stmt in party_statements:
                content_lower = stmt.content.lower()
                
                # Positive indicators
                if "witness" in content_lower and "independent" in content_lower:
                    credibility_indicators.append("Independent witness corroboration")
                if "police" in content_lower and "confirmed" in content_lower:
                    credibility_indicators.append("Police confirmation")
                
                # Negative indicators
                if "cannot remember" in content_lower or "unsure" in content_lower:
                    credibility_indicators.append("Memory uncertainty")
                if "template" in content_lower or "standard form" in content_lower:
                    credibility_indicators.append("Template-like statement")
                if len(stmt.content) < 200:
                    credibility_indicators.append("Very brief statement")
            
            analysis[party.name] = {
                "consistency": max(0.0, consistency_score),
                "credibility_indicators": credibility_indicators,
                "statement_count": len(party_statements)
            }
        
        return analysis
    
    def _extract_comprehensive_factors(
        self,
        documents: List[Document],
        facts: ConsolidatedFacts,
        incident_details: IncidentDetails,
        parties: List[Party],
        party_analysis: Dict[str, Dict]
    ) -> List[LiabilityFactor]:
        """Extract comprehensive liability factors considering multiple dimensions."""
        factors = []
        content_combined = " ".join([doc.content.lower() for doc in documents])
        
        # 1. RIGHT OF WAY FACTORS
        if incident_details.traffic_control:
            if incident_details.traffic_control == "Traffic Lights":
                # Check for red light violations
                if "ran red light" in content_combined or "red light" in content_combined:
                    factors.append(LiabilityFactor(
                        factor_type="Traffic Control Violation",
                        description=f"Red light violation at traffic light controlled intersection",
                        supports_party="Third Party at Fault" if "third party" in content_combined else "Unclear",
                        confidence=0.85,
                        evidence_references=["Traffic control device"]
                    ))
            
            elif incident_details.traffic_control == "Stop Sign":
                if "failed to stop" in content_combined or "ran stop sign" in content_combined:
                    factors.append(LiabilityFactor(
                        factor_type="Traffic Control Violation",
                        description="Failure to stop at stop sign",
                        supports_party="Third Party at Fault" if "third party" in content_combined else "Unclear",
                        confidence=0.8,
                        evidence_references=["Stop sign"]
                    ))
            
            elif incident_details.traffic_control == "Give Way":
                if "failed to give way" in content_combined or "did not yield" in content_combined:
                    factors.append(LiabilityFactor(
                        factor_type="Right of Way Violation",
                        description="Failure to give way at give way sign",
                        supports_party="Third Party at Fault" if "third party" in content_combined else "Unclear",
                        confidence=0.75,
                        evidence_references=["Give way sign"]
                    ))
        
        # 2. ROUNDABOUT SPECIFIC ANALYSIS
        if incident_details.location_type == "Roundabout":
            # Check who was already in roundabout
            if "already in roundabout" in content_combined or "circulating" in content_combined:
                factors.append(LiabilityFactor(
                    factor_type="Roundabout Right of Way",
                    description="Vehicle already circulating in roundabout has right of way",
                    supports_party="Unclear",  # Need to determine which party
                    confidence=0.7,
                    evidence_references=["Roundabout rules"]
                ))
            
            if "entered roundabout" in content_combined and "without giving way" in content_combined:
                factors.append(LiabilityFactor(
                    factor_type="Roundabout Entry Violation",
                    description="Vehicle entered roundabout without giving way to circulating traffic",
                    supports_party="Third Party at Fault" if "third party" in content_combined else "Claimant at Fault",
                    confidence=0.8,
                    evidence_references=["Roundabout entry"]
                ))
        
        # 3. VEHICLE STATUS FACTORS
        if "parked" in content_combined or "stationary" in content_combined:
            # Check if legally parked
            if "illegal" in content_combined and "park" in content_combined:
                factors.append(LiabilityFactor(
                    factor_type="Illegal Parking",
                    description="Vehicle was illegally parked, contributing to incident",
                    supports_party="Claimant at Fault" if "claimant" in content_combined else "Third Party at Fault",
                    confidence=0.6,
                    evidence_references=["Parking violation"]
                ))
            else:
                factors.append(LiabilityFactor(
                    factor_type="Vehicle Status",
                    description="Vehicle was legally parked/stationary",
                    supports_party="Third Party at Fault",
                    confidence=0.85,
                    evidence_references=["Vehicle status"]
                ))
        
        # 4. REAR-END COLLISION ANALYSIS
        if "rear" in content_combined and ("struck" in content_combined or "hit" in content_combined):
            # Check for sudden braking
            if "sudden brake" in content_combined or "braked suddenly" in content_combined:
                if "without reason" not in content_combined and "emergency" not in content_combined:
                    factors.append(LiabilityFactor(
                        factor_type="Contributory Negligence - Sudden Braking",
                        description="Lead vehicle braked suddenly, contributing to collision",
                        supports_party="Shared Liability",
                        confidence=0.5,
                        evidence_references=["Braking behavior"]
                    ))
            
            # Check following distance
            if "following too closely" in content_combined or "tailgating" in content_combined:
                factors.append(LiabilityFactor(
                    factor_type="Following Distance Violation",
                    description="Following vehicle was too close, unable to stop safely",
                    supports_party="Third Party at Fault",
                    confidence=0.75,
                    evidence_references=["Following distance"]
                ))
        
        # 5. CONTRIBUTORY NEGLIGENCE FACTORS
        for factor_name, factor_info in self.CONTRIBUTORY_NEGLIGENCE_FACTORS.items():
            keyword = factor_name.replace("_", " ")
            if keyword in content_combined:
                # Determine which party
                party_context = "Unclear"
                if "claimant" in content_combined and keyword in content_combined:
                    # Check proximity
                    claimant_idx = content_combined.find("claimant")
                    factor_idx = content_combined.find(keyword)
                    if abs(claimant_idx - factor_idx) < 100:
                        party_context = "Claimant at Fault"
                elif "third party" in content_combined and keyword in content_combined:
                    third_party_idx = content_combined.find("third party")
                    factor_idx = content_combined.find(keyword)
                    if abs(third_party_idx - factor_idx) < 100:
                        party_context = "Third Party at Fault"
                
                factors.append(LiabilityFactor(
                    factor_type=f"Contributory Negligence - {factor_info['description']}",
                    description=factor_info['description'],
                    supports_party=party_context,
                    confidence=factor_info['weight'],
                    evidence_references=[factor_name]
                ))
        
        # 6. ANIMAL STRIKE SPECIFIC ANALYSIS
        if "animal" in content_combined or "kangaroo" in content_combined or "wallaby" in content_combined:
            # Check for excessive speed
            if "speed" in content_combined and ("excessive" in content_combined or "too fast" in content_combined):
                factors.append(LiabilityFactor(
                    factor_type="Contributory Negligence - Excessive Speed",
                    description="Excessive speed in animal strike zone may indicate negligence",
                    supports_party="Claimant at Fault",
                    confidence=0.4,
                    evidence_references=["Speed assessment"]
                ))
            
            # Check for inattention
            if "did not see" in content_combined or "failed to notice" in content_combined:
                factors.append(LiabilityFactor(
                    factor_type="Driver Inattention",
                    description="Driver failed to observe animal before collision",
                    supports_party="Claimant at Fault",
                    confidence=0.3,
                    evidence_references=["Observation"]
                ))
        
        # 7. POLICE ASSESSMENT
        for doc in documents:
            if doc.document_type.value == "Police Report":
                # Extract police fault determination
                at_fault_patterns = [
                    r"at fault[:\s]+([^\n]+)",
                    r"fault[:\s]+([^\n]+)",
                    r"responsible[:\s]+([^\n]+)"
                ]
                
                for pattern in at_fault_patterns:
                    match = re.search(pattern, doc.content, re.IGNORECASE)
                    if match:
                        fault_text = match.group(1).strip().lower()
                        
                        # Determine which party
                        supports = "Unclear"
                        if "claimant" in fault_text or "driver 1" in fault_text or "vehicle 1" in fault_text:
                            supports = "Claimant at Fault"
                        elif "third party" in fault_text or "driver 2" in fault_text or "vehicle 2" in fault_text:
                            supports = "Third Party at Fault"
                        
                        factors.append(LiabilityFactor(
                            factor_type="Police Official Assessment",
                            description=f"Police report indicates: {match.group(1).strip()}",
                            supports_party=supports,
                            confidence=0.8,
                            evidence_references=[doc.document_id]
                        ))
                        break
        
        # 8. WITNESS CORROBORATION
        witness_count = len([p for p in parties if p.role == "Witness"])
        if witness_count > 0:
            # Check if witnesses support a particular version
            for doc in documents:
                if "witness" in doc.content.lower():
                    # Simple check - if witness statement aligns with a party
                    if "claimant" in doc.content.lower() and "correct" in doc.content.lower():
                        factors.append(LiabilityFactor(
                            factor_type="Witness Corroboration",
                            description=f"Witness statement supports claimant's version",
                            supports_party="Third Party at Fault",
                            confidence=0.6,
                            evidence_references=["Witness statement"]
                        ))
                    elif "third party" in doc.content.lower() and "correct" in doc.content.lower():
                        factors.append(LiabilityFactor(
                            factor_type="Witness Corroboration",
                            description=f"Witness statement supports third party's version",
                            supports_party="Claimant at Fault",
                            confidence=0.6,
                            evidence_references=["Witness statement"]
                        ))
        
        # 9. STATEMENT CONSISTENCY AND CREDIBILITY
        for party_name, analysis in party_analysis.items():
            if analysis["consistency"] < 0.8:
                factors.append(LiabilityFactor(
                    factor_type="Statement Inconsistency",
                    description=f"{party_name}'s statements show inconsistencies",
                    supports_party="Unclear",
                    confidence=0.5,
                    evidence_references=[f"{party_name} statements"]
                ))
            
            if "Template-like statement" in analysis["credibility_indicators"]:
                factors.append(LiabilityFactor(
                    factor_type="Statement Credibility",
                    description=f"{party_name}'s statement appears template-like, may lack detail",
                    supports_party="Unclear",
                    confidence=0.4,
                    evidence_references=[f"{party_name} statement quality"]
                ))
        
        # 10. DAMAGE PATTERN ANALYSIS
        if incident_details.impact_points:
            # Front-to-rear suggests rear-end
            if "Front" in incident_details.impact_points and "Rear" in incident_details.impact_points:
                factors.append(LiabilityFactor(
                    factor_type="Damage Pattern Analysis",
                    description="Damage pattern consistent with rear-end collision",
                    supports_party="Third Party at Fault",
                    confidence=0.7,
                    evidence_references=["Vehicle damage assessment"]
                ))
            
            # Side impact suggests T-bone or intersection
            if "Side" in incident_details.impact_points:
                factors.append(LiabilityFactor(
                    factor_type="Damage Pattern Analysis",
                    description="Side impact damage suggests intersection or T-bone collision",
                    supports_party="Unclear",
                    confidence=0.6,
                    evidence_references=["Vehicle damage assessment"]
                ))
        
        # 11. ROAD AND WEATHER CONDITIONS
        if incident_details.road_conditions:
            if "wet" in incident_details.road_conditions.lower() or "slippery" in incident_details.road_conditions.lower():
                factors.append(LiabilityFactor(
                    factor_type="Road Conditions",
                    description=f"Adverse road conditions ({incident_details.road_conditions}) may affect liability",
                    supports_party="Shared Liability",
                    confidence=0.4,
                    evidence_references=["Road conditions"]
                ))
        
        if incident_details.weather:
            if "rain" in incident_details.weather.lower() or "fog" in incident_details.weather.lower():
                factors.append(LiabilityFactor(
                    factor_type="Weather Conditions",
                    description=f"Adverse weather ({incident_details.weather}) may affect visibility and control",
                    supports_party="Shared Liability",
                    confidence=0.3,
                    evidence_references=["Weather conditions"]
                ))
        
        # 12. HIT AND RUN ANALYSIS
        if "hit and run" in content_combined or "fled" in content_combined or "left scene" in content_combined:
            factors.append(LiabilityFactor(
                factor_type="Post-Incident Conduct",
                description="Party left scene without providing details - strong indicator of fault",
                supports_party="Third Party at Fault",
                confidence=0.9,
                evidence_references=["Post-incident behavior"]
            ))
        
        return factors
    
    def _apply_legal_principles(
        self,
        incident_details: IncidentDetails,
        factors: List[LiabilityFactor],
        parties: List[Party]
    ) -> Dict[str, any]:
        """Apply Australian legal principles and road rules."""
        analysis = {
            "duty_of_care": "All drivers owe a duty of care to other road users",
            "breach_assessed": False,
            "causation_assessed": False,
            "applicable_rules": []
        }
        
        # Identify applicable road rules
        if incident_details.location_type == "Roundabout":
            analysis["applicable_rules"].append(self.AUSTRALIAN_ROAD_RULES["roundabout"])
        elif incident_details.traffic_control == "Traffic Lights":
            analysis["applicable_rules"].append(self.AUSTRALIAN_ROAD_RULES["traffic_lights"])
        elif incident_details.traffic_control == "Give Way":
            analysis["applicable_rules"].append(self.AUSTRALIAN_ROAD_RULES["give_way"])
        
        # Check for breach of duty
        violation_factors = [f for f in factors if "Violation" in f.factor_type or "breach" in f.description.lower()]
        if violation_factors:
            analysis["breach_assessed"] = True
            analysis["breach_factors"] = [f.description for f in violation_factors]
        
        # Assess causation
        if len(factors) > 0:
            analysis["causation_assessed"] = True
            high_confidence_factors = [f for f in factors if f.confidence > 0.7]
            analysis["causation_factors"] = [f.description for f in high_confidence_factors[:3]]
        
        return analysis
    
    def _assess_contributory_negligence(
        self,
        documents: List[Document],
        parties: List[Party],
        incident_details: IncidentDetails,
        factors: List[LiabilityFactor]
    ) -> Dict[str, any]:
        """Assess contributory negligence for each party."""
        contributory = {
            "claimant_contributory": [],
            "third_party_contributory": [],
            "shared_liability_indicated": False
        }
        
        # Extract contributory negligence factors
        contributory_factors = [f for f in factors if "Contributory" in f.factor_type]
        
        for factor in contributory_factors:
            if "Claimant" in factor.supports_party:
                contributory["claimant_contributory"].append({
                    "factor": factor.description,
                    "weight": factor.confidence
                })
            elif "Third Party" in factor.supports_party:
                contributory["third_party_contributory"].append({
                    "factor": factor.description,
                    "weight": factor.confidence
                })
        
        # Determine if shared liability is indicated
        if len(contributory["claimant_contributory"]) > 0 and len(contributory["third_party_contributory"]) > 0:
            contributory["shared_liability_indicated"] = True
        
        # Calculate contributory percentages
        claimant_weight = sum(c["weight"] for c in contributory["claimant_contributory"])
        third_party_weight = sum(c["weight"] for c in contributory["third_party_contributory"])
        
        if claimant_weight > 0 or third_party_weight > 0:
            total_weight = claimant_weight + third_party_weight
            if total_weight > 0:
                contributory["claimant_percentage"] = int((claimant_weight / total_weight) * 100)
                contributory["third_party_percentage"] = int((third_party_weight / total_weight) * 100)
        
        return contributory
    
    def _determine_complex_liability(
        self,
        factors: List[LiabilityFactor],
        incident_details: IncidentDetails,
        parties: List[Party],
        legal_analysis: Dict,
        contributory_negligence: Dict,
        gaps: List[Gap],
        conflicts: List[Conflict]
    ) -> Dict[str, any]:
        """Determine liability considering all complex factors."""
        # Weight factors by confidence and type
        claimant_weight = 0.0
        third_party_weight = 0.0
        
        # High-weight factors (police assessment, clear violations)
        high_weight_factors = [f for f in factors if f.confidence > 0.75]
        for factor in high_weight_factors:
            if "Claimant" in factor.supports_party:
                claimant_weight += factor.confidence * 2.0  # Double weight for high confidence
            elif "Third Party" in factor.supports_party:
                third_party_weight += factor.confidence * 2.0
        
        # Medium-weight factors
        medium_weight_factors = [f for f in factors if 0.5 < f.confidence <= 0.75]
        for factor in medium_weight_factors:
            if "Claimant" in factor.supports_party:
                claimant_weight += factor.confidence
            elif "Third Party" in factor.supports_party:
                third_party_weight += factor.confidence
        
        # Low-weight factors
        low_weight_factors = [f for f in factors if f.confidence <= 0.5]
        for factor in low_weight_factors:
            if "Claimant" in factor.supports_party:
                claimant_weight += factor.confidence * 0.5
            elif "Third Party" in factor.supports_party:
                third_party_weight += factor.confidence * 0.5
        
        # Apply contributory negligence adjustments
        if contributory_negligence.get("shared_liability_indicated"):
            # Both parties have contributory factors
            if claimant_weight > third_party_weight:
                # Claimant more at fault, but third party contributed
                total = claimant_weight + third_party_weight
                third_party_pct = int((third_party_weight / total) * 30)  # Cap at 30% for contributory
                return {
                    "liability": "Shared Liability",
                    "percentage": {
                        "Claimant": 100 - third_party_pct,
                        "Third Party": third_party_pct
                    }
                }
            elif third_party_weight > claimant_weight:
                total = claimant_weight + third_party_weight
                claimant_pct = int((claimant_weight / total) * 30)
                return {
                    "liability": "Shared Liability",
                    "percentage": {
                        "Claimant": claimant_pct,
                        "Third Party": 100 - claimant_pct
                    }
                }
            else:
                # Equal contributory negligence
                return {
                    "liability": "Shared Liability",
                    "percentage": {"Claimant": 50, "Third Party": 50}
                }
        
        # Determine primary liability
        weight_difference = abs(claimant_weight - third_party_weight)
        total_weight = claimant_weight + third_party_weight
        
        if total_weight == 0:
            return {
                "liability": "Insufficient Information",
                "percentage": None
            }
        
        # Strong indication (>3x difference)
        if weight_difference > total_weight * 0.6:
            if claimant_weight > third_party_weight:
                return {
                    "liability": "Claimant at Fault",
                    "percentage": {"Claimant": 100, "Third Party": 0}
                }
            else:
                return {
                    "liability": "Third Party at Fault",
                    "percentage": {"Claimant": 0, "Third Party": 100}
                }
        
        # Moderate indication (shared liability likely)
        elif weight_difference > total_weight * 0.2:
            if claimant_weight > third_party_weight:
                claimant_pct = int(70 + (weight_difference / total_weight) * 20)
                return {
                    "liability": "Shared Liability",
                    "percentage": {
                        "Claimant": claimant_pct,
                        "Third Party": 100 - claimant_pct
                    }
                }
            else:
                third_party_pct = int(70 + (weight_difference / total_weight) * 20)
                return {
                    "liability": "Shared Liability",
                    "percentage": {
                        "Claimant": 100 - third_party_pct,
                        "Third Party": third_party_pct
                    }
                }
        
        # Close call - shared liability
        else:
            # Calculate percentages based on weights
            claimant_pct = int((claimant_weight / total_weight) * 100)
            return {
                "liability": "Shared Liability",
                "percentage": {
                    "Claimant": claimant_pct,
                    "Third Party": 100 - claimant_pct
                }
            }
    
    def _extract_party_actions(self, documents: List[Document], parties: List[Party]) -> Dict[str, List[str]]:
        """Extract what each party did from their statements - detailed and argumentative."""
        party_actions = {}
        
        for party in parties:
            if not party.statement_available:
                continue
            
            actions = []
            # Find party's statements
            party_docs = [
                doc for doc in documents
                if party.name.lower() in doc.content.lower() and
                ("statement" in doc.document_type.value.lower() or doc.document_type.value == "FNOL")
            ]
            
            for doc in party_docs:
                content = doc.content
                
                # Extract actions - what the party says they did
                action_patterns = [
                    (r"i (?:was|am) (?:driving|traveling|proceeding)", "Driving action"),
                    (r"i (?:stopped|braked|slowed)", "Braking action"),
                    (r"i (?:turned|changed lanes|entered)", "Maneuver action"),
                    (r"i (?:saw|observed|noticed)", "Observation"),
                    (r"i (?:did not|failed to|could not)", "Failure to act"),
                    (r"(?:the other|other vehicle|they) (?:struck|hit|collided)", "Other party action"),
                    (r"(?:the other|other vehicle|they) (?:ran|failed|did not)", "Other party violation"),
                    (r"i (?:had|was given) (?:right of way|right-of-way)", "Right of way claim"),
                    (r"(?:speed|traveling|driving) (?:at|approximately) (\d+)", "Speed claim"),
                    (r"(?:traffic light|light) (?:was|showed) (?:red|amber|green)", "Traffic light observation"),
                ]
                
                for pattern, action_type in action_patterns:
                    matches = re.finditer(pattern, content, re.IGNORECASE)
                    for match in matches:
                        # Get context around the match
                        start = max(0, match.start() - 50)
                        end = min(len(content), match.end() + 100)
                        context = content[start:end].strip()
                        
                        # Clean up context
                        context = re.sub(r'\s+', ' ', context)
                        if len(context) > 200:
                            context = context[:197] + "..."
                        
                        actions.append(f"{action_type}: {context}")
            
            if actions:
                party_actions[party.name] = actions[:5]  # Limit to 5 most relevant
        
        return party_actions
    
    def _identify_detailed_evidence(
        self,
        documents: List[Document],
        liability_result: Dict,
        factors: List[LiabilityFactor],
        parties: List[Party],
        legal_analysis: Dict
    ) -> List[str]:
        """Identify detailed, argumentative supporting evidence showing what each party did."""
        evidence = []
        supporting_party = liability_result["liability"]
        
        # Extract what each party did from statements
        party_actions = self._extract_party_actions(documents, parties)
        
        # Build argumentative evidence based on liability determination
        if supporting_party == "Third Party at Fault":
            # Show what third party did wrong
            third_party = [p for p in parties if p.role == "Third Party"]
            if third_party and third_party[0].name in party_actions:
                evidence.append(f"THIRD PARTY ACTIONS (from {third_party[0].name}'s statement):")
                for action in party_actions[third_party[0].name][:3]:
                    evidence.append(f"  • {action}")
            
            # Show what claimant did correctly
            claimant = [p for p in parties if p.role == "Claimant"]
            if claimant and claimant[0].name in party_actions:
                evidence.append(f"\nCLAIMANT ACTIONS (from {claimant[0].name}'s statement):")
                for action in party_actions[claimant[0].name][:2]:
                    evidence.append(f"  • {action}")
        
        elif supporting_party == "Claimant at Fault":
            # Show what claimant did wrong
            claimant = [p for p in parties if p.role == "Claimant"]
            if claimant and claimant[0].name in party_actions:
                evidence.append(f"CLAIMANT ACTIONS (from {claimant[0].name}'s statement):")
                for action in party_actions[claimant[0].name][:3]:
                    evidence.append(f"  • {action}")
            
            # Show what third party did correctly
            third_party = [p for p in parties if p.role == "Third Party"]
            if third_party and third_party[0].name in party_actions:
                evidence.append(f"\nTHIRD PARTY ACTIONS (from {third_party[0].name}'s statement):")
                for action in party_actions[third_party[0].name][:2]:
                    evidence.append(f"  • {action}")
        
        elif supporting_party == "Shared Liability":
            # Show actions from both parties
            claimant = [p for p in parties if p.role == "Claimant"]
            third_party = [p for p in parties if p.role == "Third Party"]
            
            if claimant and claimant[0].name in party_actions:
                evidence.append(f"CLAIMANT ACTIONS contributing to incident:")
                for action in party_actions[claimant[0].name][:2]:
                    evidence.append(f"  • {action}")
            
            if third_party and third_party[0].name in party_actions:
                evidence.append(f"\nTHIRD PARTY ACTIONS contributing to incident:")
                for action in party_actions[third_party[0].name][:2]:
                    evidence.append(f"  • {action}")
        
        # Add high-confidence factors with detailed explanation
        high_conf_factors = [f for f in factors if f.confidence > 0.7]
        if high_conf_factors:
            evidence.append(f"\nKEY FACTORS SUPPORTING ASSESSMENT:")
            for factor in high_conf_factors[:4]:
                if factor.supports_party == supporting_party or (
                    supporting_party == "Shared Liability" and factor.supports_party != "Unclear"
                ):
                    evidence.append(f"  • {factor.factor_type}: {factor.description} (Confidence: {factor.confidence:.0%})")
        
        # Police assessment with detail
        police_factors = [f for f in factors if "Police" in f.factor_type]
        for factor in police_factors:
            evidence.append(f"\nPOLICE OFFICIAL ASSESSMENT:")
            evidence.append(f"  • {factor.description}")
        
        # Legal breach details
        if legal_analysis.get("breach_assessed"):
            breach_factors = legal_analysis.get("breach_factors", [])
            if breach_factors:
                evidence.append(f"\nLEGAL BREACH IDENTIFIED:")
                for breach in breach_factors[:2]:
                    evidence.append(f"  • {breach}")
        
        # Witness corroboration with detail
        witnesses = [p for p in parties if p.role == "Witness"]
        if witnesses:
            evidence.append(f"\nINDEPENDENT WITNESS CORROBORATION:")
            evidence.append(f"  • {len(witnesses)} independent witness(es) available")
            # Try to extract witness statements
            for doc in documents:
                if "witness" in doc.content.lower()[:200]:
                    # Extract key witness observation
                    witness_match = re.search(r"witness[^:]*:([^\n]{50,150})", doc.content, re.IGNORECASE)
                    if witness_match:
                        evidence.append(f"  • Witness observation: {witness_match.group(1).strip()}")
                        break
        
        return evidence[:15]  # Allow more evidence items
    
    def _identify_contradicting_evidence(
        self,
        documents: List[Document],
        liability_result: Dict,
        factors: List[LiabilityFactor],
        parties: List[Party]
    ) -> List[str]:
        """Identify evidence contradicting the recommendation."""
        evidence = []
        supporting_party = liability_result["liability"]
        
        # Find contradicting factors
        if supporting_party == "Third Party at Fault":
            contradicting = [f for f in factors if "Claimant" in f.supports_party and f.confidence > 0.5]
        elif supporting_party == "Claimant at Fault":
            contradicting = [f for f in factors if "Third Party" in f.supports_party and f.confidence > 0.5]
        else:
            contradicting = []
        
        for factor in contradicting:
            evidence.append(f"{factor.factor_type}: {factor.description}")
        
        # Check for conflicting statements
        for party in parties:
            if party.role in ["Third Party", "Other Driver"] and party.statement_available:
                if supporting_party == "Third Party at Fault":
                    evidence.append(f"{party.name}'s statement may contradict assessment")
        
        return evidence[:6]
    
    def _identify_critical_missing_info(
        self,
        documents: List[Document],
        gaps: List[Gap],
        conflicts: List[Conflict],
        facts: ConsolidatedFacts,
        incident_details: IncidentDetails,
        parties: List[Party]
    ) -> List[str]:
        """Identify critical missing information for liability determination."""
        missing = []
        
        # Party information
        third_party = [p for p in parties if p.role == "Third Party"]
        if not third_party:
            if incident_details.incident_type and "single vehicle" not in incident_details.incident_type.lower():
                missing.append("Third party identification and contact details - Critical for liability assessment")
        
        # Statements
        claimant_has_stmt = any(p.statement_available for p in parties if p.role == "Claimant")
        third_party_has_stmt = any(p.statement_available for p in parties if p.role == "Third Party")
        
        if not claimant_has_stmt:
            missing.append("Claimant statement - Essential first-hand account of incident")
        if not third_party_has_stmt and third_party:
            missing.append("Third party statement - Critical alternative account for comparison")
        
        # Police report
        if not facts.police_event_number:
            missing.append("Police report - Official assessment often includes fault determination")
        
        # Witnesses
        witnesses = [p for p in parties if p.role == "Witness"]
        if not witnesses and incident_details.location_type != "Parking":
            missing.append("Independent witness statements - Provide objective accounts")
        
        # Evidence
        has_photos = any("photo" in doc.document_type.value.lower() for doc in documents)
        if not has_photos:
            missing.append("Photographic evidence - Visual documentation of damage and scene positioning")
        
        # Traffic camera / dashcam
        if incident_details.traffic_control == "Traffic Lights":
            missing.append("Traffic camera footage - Would provide definitive evidence of light sequence")
        
        # Specific to incident type
        if incident_details.location_type == "Roundabout":
            missing.append("Detailed roundabout entry sequence - Who entered when is critical")
        
        if "animal" in incident_details.incident_type.lower():
            missing.append("Speed at time of impact - Critical for assessing driver negligence")
            missing.append("Road conditions and visibility assessment")
        
        # High-priority gaps
        high_gaps = [g for g in gaps if g.severity == "High"]
        for gap in high_gaps[:3]:
            missing.append(f"{gap.gap_type}: {gap.required_item}")
        
        return missing[:10]
    
    def _calculate_sophisticated_confidence(
        self,
        factors: List[LiabilityFactor],
        gaps: List[Gap],
        conflicts: List[Conflict],
        facts: ConsolidatedFacts,
        parties: List[Party],
        incident_details: IncidentDetails,
        legal_analysis: Dict
    ) -> Tuple[float, str]:
        """Calculate sophisticated confidence score considering multiple dimensions."""
        base_score = 50.0  # Start lower for complexity
        
        # Factor quality and quantity
        high_conf_factors = [f for f in factors if f.confidence > 0.7]
        if len(high_conf_factors) >= 3:
            base_score += 15
        elif len(high_conf_factors) >= 2:
            base_score += 10
        elif len(high_conf_factors) >= 1:
            base_score += 5
        
        if len(factors) < 3:
            base_score -= 10
        
        # Party information completeness
        claimant_complete = any(p.statement_available for p in parties if p.role == "Claimant")
        third_party_complete = any(p.statement_available for p in parties if p.role == "Third Party")
        
        if claimant_complete and third_party_complete:
            base_score += 10
        elif claimant_complete or third_party_complete:
            base_score += 5
        
        # Police report
        if facts.police_event_number:
            base_score += 8
        
        # Witnesses
        witness_count = len([p for p in parties if p.role == "Witness"])
        if witness_count >= 2:
            base_score += 8
        elif witness_count == 1:
            base_score += 4
        
        # Legal analysis completeness
        if legal_analysis.get("breach_assessed") and legal_analysis.get("causation_assessed"):
            base_score += 7
        
        # Incident detail completeness
        if incident_details.traffic_control:
            base_score += 5
        if incident_details.road_conditions:
            base_score += 3
        if incident_details.weather:
            base_score += 2
        
        # Penalties for gaps and conflicts
        high_gaps = len([g for g in gaps if g.severity == "High"])
        base_score -= high_gaps * 8
        
        high_conflicts = len([c for c in conflicts if c.severity == "High"])
        base_score -= high_conflicts * 8
        
        # Complexity penalty (more complex incidents = lower confidence)
        if incident_details.location_type in ["Roundabout", "Intersection"]:
            base_score -= 5
        if "animal" in incident_details.incident_type.lower():
            base_score -= 3
        
        # Clamp between 0 and 100
        confidence_score = max(0, min(100, base_score))
        
        # Determine level
        if confidence_score >= 75:
            level = "High"
        elif confidence_score >= 50:
            level = "Medium"
        else:
            level = "Low"
        
        return confidence_score, level
    
    def _generate_comprehensive_rationale(
        self,
        liability_result: Dict,
        factors: List[LiabilityFactor],
        incident_details: IncidentDetails,
        parties: List[Party],
        legal_analysis: Dict,
        contributory_negligence: Dict,
        confidence_level: str
    ) -> str:
        """Generate comprehensive rationale explaining the assessment."""
        rationale_parts = []
        
        liability = liability_result["liability"]
        percentage = liability_result.get("percentage")
        
        # Introduction
        rationale_parts.append(
            f"This PRELIMINARY liability assessment is based on comprehensive analysis of available documentation, "
            f"considering multiple parties, incident circumstances, Australian road rules, and legal principles."
        )
        
        # Incident context
        rationale_parts.append(
            f"\nINCIDENT CONTEXT:\n"
            f"The incident occurred at a {incident_details.location_type.lower()} location, "
            f"classified as: {incident_details.incident_type}."
        )
        
        if incident_details.traffic_control:
            rationale_parts.append(
                f"Traffic control: {incident_details.traffic_control}. "
            )
        
        # Parties involved
        party_names = [p.name for p in parties if p.role in ["Claimant", "Third Party"]]
        if party_names:
            rationale_parts.append(
                f"\nPARTIES INVOLVED:\n"
                f"Identified parties: {', '.join(party_names[:3])}."
            )
        
        # Primary liability determination
        rationale_parts.append(
            f"\nLIABILITY DETERMINATION:\n"
            f"Recommended assessment: {liability}."
        )
        
        if percentage:
            if liability == "Shared Liability":
                rationale_parts.append(
                    f"Liability apportionment: Claimant {percentage.get('Claimant', 0)}% / "
                    f"Third Party {percentage.get('Third Party', 0)}%."
                )
        
        # Key factors
        key_factors = sorted(factors, key=lambda x: x.confidence, reverse=True)[:5]
        if key_factors:
            rationale_parts.append(
                f"\nKEY FACTORS INFLUENCING ASSESSMENT:"
            )
            for i, factor in enumerate(key_factors, 1):
                rationale_parts.append(
                    f"{i}. {factor.factor_type}: {factor.description} "
                    f"(Confidence: {factor.confidence:.0%})"
                )
        
        # Contributory negligence
        if contributory_negligence.get("shared_liability_indicated"):
            rationale_parts.append(
                f"\nCONTRIBUTORY NEGLIGENCE:\n"
                f"Both parties demonstrated factors contributing to the incident."
            )
            if contributory_negligence.get("claimant_contributory"):
                rationale_parts.append(
                    f"Claimant contributory factors: "
                    f"{', '.join([c['factor'] for c in contributory_negligence['claimant_contributory'][:2]])}"
                )
            if contributory_negligence.get("third_party_contributory"):
                rationale_parts.append(
                    f"Third party contributory factors: "
                    f"{', '.join([c['factor'] for c in contributory_negligence['third_party_contributory'][:2]])}"
                )
        
        # Legal principles
        if legal_analysis.get("applicable_rules"):
            rationale_parts.append(
                f"\nAPPLICABLE ROAD RULES:\n"
            )
            for rule in legal_analysis["applicable_rules"][:2]:
                rationale_parts.append(
                    f"- {rule['rule']} (Complexity: {rule['complexity']})"
                )
        
        # Confidence statement
        rationale_parts.append(
            f"\nCONFIDENCE LEVEL: {confidence_level}.\n"
            f"This assessment reflects the complexity of liability determination and is based on available "
            f"documentation. Additional information may alter the assessment."
        )
        
        return "\n".join(rationale_parts)
    
    def _generate_detailed_consultant_guidance(
        self,
        liability_result: Dict,
        missing_info: List[str],
        confidence_level: str,
        parties: List[Party],
        incident_details: IncidentDetails,
        contributory_negligence: Dict
    ) -> str:
        """Generate detailed guidance for the consultant - avoiding repetition."""
        guidance_parts = []
        
        liability = liability_result["liability"]
        
        # Confidence-based opening
        if confidence_level == "High":
            guidance_parts.append(
                f"This PRELIMINARY assessment indicates {liability} with HIGH confidence. "
                f"However, liability adjudication is complex and requires careful review of all evidence."
            )
        elif confidence_level == "Medium":
            guidance_parts.append(
                f"This PRELIMINARY assessment indicates {liability} with MODERATE confidence. "
                f"Additional investigation and evidence review is recommended before final determination."
            )
        else:
            guidance_parts.append(
                f"This PRELIMINARY assessment indicates {liability} with LOW confidence due to incomplete "
                f"or conflicting information. DO NOT proceed with final liability determination until "
                f"critical gaps are addressed."
            )
        
        # Review steps - concise and actionable
        guidance_parts.append(
            "\nREVIEW CHECKLIST:\n"
            f"✓ Verify party identification: {', '.join([p.name for p in parties[:3]])}\n"
            "✓ Cross-reference statements for consistency and credibility\n"
            f"✓ Analyze incident circumstances: {incident_details.incident_type} at {incident_details.location_type}"
        )
        
        if incident_details.traffic_control:
            guidance_parts.append(f"   - Traffic control: {incident_details.traffic_control}")
        
        if contributory_negligence.get("shared_liability_indicated"):
            guidance_parts.append(
                "✓ Assess contributory negligence and apportionment\n"
            )
        
        if missing_info:
            guidance_parts.append(
                "\nCRITICAL MISSING INFORMATION:\n"
            )
            for i, info in enumerate(missing_info[:4], 1):
                guidance_parts.append(f"{i}. {info}")
        
        guidance_parts.append(
            "\nAPPLY LEGAL FRAMEWORK:\n"
            "• Duty of care → Breach → Causation\n"
            "• Contributory negligence assessment\n"
            "• Applicable Australian Road Rules\n"
            "• Professional judgment and company guidelines"
        )
        
        # Warnings only if critical
        if liability == "Insufficient Information":
            guidance_parts.append(
                "\n⚠️ CRITICAL: Insufficient information - do not proceed until gaps addressed."
            )
        elif confidence_level == "Low":
            guidance_parts.append(
                "\n⚠️ LOW CONFIDENCE: Exercise extreme caution - obtain additional evidence."
            )
        
        guidance_parts.append(
            "\nNOTE: This is a PRELIMINARY automated assessment. Final determination requires "
            "professional judgment and comprehensive evidence review."
        )
        
        return "\n".join(guidance_parts)
