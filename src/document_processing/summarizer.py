"""
Document summarization and fact extraction module (FR-3).
"""
import re
from datetime import datetime
from typing import List, Dict, Tuple as TypingTuple
from dateutil import parser

from src.models import Document, Entity, TimelineEvent, ConsolidatedFacts


class DocumentSummarizer:
    """Summarizes documents and extracts facts."""
    
    def summarize_documents(self, documents: List[Document]) -> Dict[str, str]:
        """
        Generate concise summaries per document.
        
        Args:
            documents: List of documents
        
        Returns:
            Dictionary mapping document_id to summary
        """
        summaries = {}
        
        for doc in documents:
            summary = self._generate_summary(doc)
            summaries[doc.document_id] = summary
        
        return summaries
    
    def extract_facts(self, documents: List[Document]) -> ConsolidatedFacts:
        """
        Extract structured entities and facts from all documents.
        
        Args:
            documents: List of documents
        
        Returns:
            ConsolidatedFacts object
        """
        claim_id = documents[0].claim_id if documents else "UNKNOWN"
        
        entities = {
            "claimants": [],
            "drivers": [],
            "vehicles": [],
            "damage_areas": [],
            "witness_names": [],
            "registration_numbers": [],
        }
        
        incident_datetime = None
        incident_location = None
        police_event_number = None
        policy_number = None
        
        timeline_events = []
        fact_mapping = {}
        
        for doc in documents:
            # Extract entities from this document
            doc_entities = self._extract_entities_from_document(doc)
            
            # Merge entities
            for entity_type, entity_list in doc_entities.items():
                if entity_type in entities:
                    entities[entity_type].extend(entity_list)
            
            # Extract key facts
            doc_facts = self._extract_key_facts(doc)
            
            if doc_facts.get("incident_datetime") and not incident_datetime:
                incident_datetime = doc_facts["incident_datetime"]
            if doc_facts.get("incident_location") and not incident_location:
                incident_location = doc_facts["incident_location"]
            if doc_facts.get("police_event_number") and not police_event_number:
                police_event_number = doc_facts["police_event_number"]
            if doc_facts.get("policy_number") and not policy_number:
                policy_number = doc_facts["policy_number"]
            
            # Create timeline events
            if doc_facts.get("incident_datetime"):
                timeline_events.append(TimelineEvent(
                    event_id=f"EVT-{doc.document_id}",
                    event_type="Incident",
                    description=f"Incident occurred at {doc_facts.get('incident_location', 'unknown location')}",
                    timestamp=doc_facts["incident_datetime"],
                    source_document=doc.document_id,
                    source_reference=f"Document {doc.document_id}"
                ))
            
            timeline_events.append(TimelineEvent(
                event_id=f"EVT-{doc.document_id}-DOC",
                event_type="Document Created",
                description=f"{doc.document_type.value} created",
                timestamp=doc.created_date,
                source_document=doc.document_id,
                source_reference=f"Document {doc.document_id}"
            ))
            
            # Map facts to source
            fact_mapping[doc.document_id] = doc_facts
        
        # Deduplicate entities
        unique_claimants = self._deduplicate_entities(entities["claimants"])
        unique_drivers = self._deduplicate_entities(entities["drivers"])
        unique_vehicles = self._deduplicate_entities(entities["vehicles"])
        unique_registrations = list(set(entities["registration_numbers"]))
        unique_damage = list(set(entities["damage_areas"]))
        unique_witnesses = list(set(entities["witness_names"]))
        
        # Sort timeline
        timeline_events.sort(key=lambda x: x.timestamp)
        
        return ConsolidatedFacts(
            claim_id=claim_id,
            claimants=[Entity(entity_type="Person", value=c, confidence=0.9, source_documents=[claim_id], source_paragraphs=[]) 
                      for c in unique_claimants],
            drivers=[Entity(entity_type="Person", value=d, confidence=0.9, source_documents=[claim_id], source_paragraphs=[]) 
                    for d in unique_drivers],
            vehicles=[Entity(entity_type="Vehicle", value=v, confidence=0.9, source_documents=[claim_id], source_paragraphs=[]) 
                     for v in unique_vehicles],
            incident_datetime=incident_datetime,
            incident_location=incident_location,
            damage_areas=unique_damage,
            witness_names=unique_witnesses,
            police_event_number=police_event_number,
            policy_number=policy_number,
            registration_numbers=unique_registrations,
            master_timeline=timeline_events,
            fact_mapping={k: [f"{k}:{v}"] for k, v in fact_mapping.items()}
        )
    
    def _generate_summary(self, doc: Document) -> str:
        """Generate a concise summary for a document."""
        content = doc.content[:500]  # First 500 chars
        
        # Extract key sentences
        sentences = re.split(r'[.!?]\s+', content)
        key_sentences = []
        
        keywords = {
            DocumentType.FNOL: ["incident", "claim", "vehicle", "damage"],
            DocumentType.CLAIMANT_STATEMENT: ["incident", "driving", "collision", "occurred"],
            DocumentType.POLICE_REPORT: ["event", "officer", "collision", "vehicles"],
            DocumentType.REPAIR_QUOTE: ["repair", "quote", "damage", "amount"],
        }
        
        doc_keywords = keywords.get(doc.document_type, [])
        
        for sentence in sentences[:10]:  # First 10 sentences
            if any(kw.lower() in sentence.lower() for kw in doc_keywords):
                key_sentences.append(sentence.strip())
        
        if key_sentences:
            summary = ". ".join(key_sentences[:3]) + "."
        else:
            summary = content[:200] + "..."
        
        return summary
    
    def _extract_entities_from_document(self, doc: Document) -> Dict[str, List[str]]:
        """Extract entities from a single document."""
        entities = {
            "claimants": [],
            "drivers": [],
            "vehicles": [],
            "damage_areas": [],
            "witness_names": [],
            "registration_numbers": [],
        }
        
        content = doc.content
        
        # Extract names (simple pattern - in production would use NER)
        name_patterns = [
            r"Name:\s*([A-Z][a-z]+ [A-Z][a-z]+)",
            r"Claimant:\s*([A-Z][a-z]+ [A-Z][a-z]+)",
            r"Driver:\s*([A-Z][a-z]+ [A-Z][a-z]+)",
            r"Statement of:\s*([A-Z][a-z]+ [A-Z][a-z]+)",
        ]
        
        for pattern in name_patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                if "claimant" in pattern.lower():
                    entities["claimants"].append(match)
                elif "driver" in pattern.lower():
                    entities["drivers"].append(match)
                else:
                    entities["claimants"].append(match)
        
        # Extract vehicle registrations
        reg_patterns = [
            r"Registration:\s*([A-Z0-9-]+)",
            r"Rego:\s*([A-Z0-9-]+)",
            r"License Plate:\s*([A-Z0-9-]+)",
        ]
        
        for pattern in reg_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            entities["registration_numbers"].extend(matches)
        
        # Extract damage areas
        damage_keywords = ["bumper", "quarter panel", "headlight", "bonnet", "tail light", "side panel"]
        for keyword in damage_keywords:
            if keyword.lower() in content.lower():
                entities["damage_areas"].append(keyword.title())
        
        # Extract witness names
        witness_patterns = [
            r"Witness\s+\d+:\s*([A-Z][a-z]+ [A-Z][a-z]+)",
            r"Witness:\s*([A-Z][a-z]+ [A-Z][a-z]+)",
        ]
        
        for pattern in witness_patterns:
            matches = re.findall(pattern, content)
            entities["witness_names"].extend(matches)
        
        return entities
    
    def _extract_key_facts(self, doc: Document) -> Dict:
        """Extract key facts from document."""
        facts = {}
        content = doc.content
        
        # Extract incident date/time
        date_patterns = [
            r"Date of Loss:\s*([0-9]{4}-[0-9]{2}-[0-9]{2}\s+[0-9]{2}:[0-9]{2})",
            r"Incident Date:\s*([0-9]{4}-[0-9]{2}-[0-9]{2}\s+[0-9]{2}:[0-9]{2})",
            r"Date/Time:\s*([0-9]{4}-[0-9]{2}-[0-9]{2}\s+[0-9]{2}:[0-9]{2})",
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, content)
            if match:
                try:
                    facts["incident_datetime"] = parser.parse(match.group(1))
                    break
                except:
                    pass
        
        # Extract location
        location_patterns = [
            r"Location:\s*([^\n]+)",
            r"Incident Location:\s*([^\n]+)",
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, content)
            if match:
                facts["incident_location"] = match.group(1).strip()
                break
        
        # Extract police event number
        event_match = re.search(r"Event Number:\s*([A-Z0-9-]+)", content)
        if event_match:
            facts["police_event_number"] = event_match.group(1)
        
        # Extract policy number
        policy_match = re.search(r"Policy Number:\s*([A-Z0-9-]+)", content)
        if policy_match:
            facts["policy_number"] = policy_match.group(1)
        
        return facts
    
    def _deduplicate_entities(self, entities: List[str]) -> List[str]:
        """Deduplicate entity list."""
        seen = set()
        unique = []
        for entity in entities:
            if entity.lower() not in seen:
                seen.add(entity.lower())
                unique.append(entity)
        return unique
