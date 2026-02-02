"""
Main LiabilityIQ processor - orchestrates all modules.
"""
import yaml
from typing import Dict, Any, Optional
from datetime import datetime

from src.models import ClaimDossier
from src.document_processing.document_retriever import DocumentRetriever
from src.document_processing.normalizer import DocumentNormalizer
from src.document_processing.summarizer import DocumentSummarizer
from src.document_processing.ai_summarizer import AISummarizer
from src.ai.llm_service import LLMService
from src.analysis.bed_checker import BEDChecker
from src.analysis.risk_detector import RiskDetector
from src.analysis.recommendations import RecommendationGenerator
from src.analysis.liability_analyzer import LiabilityAnalyzer
from src.output.dossier_generator import DossierGenerator


class LiabilityProcessor:
    """Main processor for liability determination."""
    
    def __init__(self, config_path: str = "config/config.yaml", progress_callback=None):
        """
        Initialize processor with configuration.
        
        Args:
            config_path: Path to config file
            progress_callback: Optional callback for progress updates
        """
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.progress_callback = progress_callback
        
        # Initialize AI service if enabled
        ai_config = self.config.get("ai", {})
        self.use_ai = ai_config.get("enabled", False)
        
        if self.use_ai:
            self.llm_service = LLMService(
                api_key=None,  # Will use env var
                model=ai_config.get("model", "gpt-4o-mini"),
                use_ai=True
            )
            self.ai_summarizer = AISummarizer(self.llm_service)
            print("[OK] AI/LLM service initialized")
        else:
            self.llm_service = None
            self.ai_summarizer = None
            print("[INFO] Using pattern matching (AI disabled)")
        
        self.retriever = DocumentRetriever()
        self.normalizer = DocumentNormalizer()
        self.summarizer = DocumentSummarizer()  # Fallback summarizer
        # BED checker with reload on check enabled (allows live updates)
        self.bed_checker = BEDChecker(self.config["bed"]["path"], reload_on_check=True)
        self.risk_detector = RiskDetector(self.config)
        self.recommendation_generator = RecommendationGenerator()
        self.liability_analyzer = LiabilityAnalyzer()
        self.dossier_generator = DossierGenerator(
            output_format=self.config["output"]["dossier_format"]
        )
    
    def process_claim(
        self, 
        claim_id: str, 
        point_x: Optional[datetime] = None
    ) -> ClaimDossier:
        """
        Process a claim through the full pipeline.
        
        Args:
            claim_id: Claim ID to process
            point_x: Optional cutoff timestamp
        
        Returns:
            Complete ClaimDossier
        """
        # FR-1: Document Retrieval
        print(f"[FR-1] Retrieving documents for claim {claim_id}...")
        documents = self.retriever.retrieve_documents(claim_id, point_x)
        
        if not documents:
            raise ValueError(f"No documents found for claim {claim_id}")
        
        print(f"  Found {len(documents)} documents")
        
        # FR-2: Normalization & Classification
        print(f"[FR-2] Normalizing and classifying documents...")
        documents = self.normalizer.normalize_and_classify(documents)
        print(f"  Classified {len(documents)} documents")
        
        # FR-3: Summarization & Fact Extraction
        if self.use_ai and self.ai_summarizer:
            print(f"[FR-3] [AI] AI-powered summarization and fact extraction...")
            document_summaries = self.ai_summarizer.summarize_documents(
                documents, 
                progress_callback=self.progress_callback
            )
            # Still use regular extractor for now, but enhance with AI if available
            consolidated_facts = self.summarizer.extract_facts(documents)
            
            # Enhance with AI-extracted entities if available
            if self.config.get("ai", {}).get("use_ai_for_entity_extraction", False):
                ai_entities = self.ai_summarizer.extract_facts_with_ai(
                    documents,
                    progress_callback=self.progress_callback
                )
                # Merge AI entities with extracted facts
                if ai_entities:
                    # Update consolidated facts with AI-extracted data
                    pass  # Can enhance here
        else:
            print(f"[FR-3] Summarizing documents and extracting facts (pattern matching)...")
            document_summaries = self.summarizer.summarize_documents(documents)
            consolidated_facts = self.summarizer.extract_facts(documents)
        
        print(f"  Extracted {len(consolidated_facts.claimants)} claimants, {len(consolidated_facts.vehicles)} vehicles")
        
        # FR-4: BED Cross-Check
        print(f"[FR-4] Cross-checking against Baseline Expectations Document...")
        readiness_index = self.bed_checker.check_requirements(documents, consolidated_facts)
        print(f"  Readiness Index: {readiness_index.overall_score:.1f}/100 ({readiness_index.confidence_level})")
        
        # FR-5: Risk, Gap & Conflict Detection
        print(f"[FR-5] Detecting risks, gaps, and conflicts...")
        gaps, conflicts, risks = self.risk_detector.detect_all(documents, consolidated_facts)
        print(f"  Found {len(gaps)} gaps, {len(conflicts)} conflicts, {len(risks)} risks")
        
        # FR-6: Recommendations & Next Steps
        print(f"[FR-6] Generating recommendations...")
        recommendations = self.recommendation_generator.generate_recommendations(
            gaps, conflicts, risks, readiness_index
        )
        print(f"  Generated {len(recommendations)} recommendations")
        
        # Liability Analysis
        print(f"[LIABILITY] Analyzing liability...")
        liability_assessment = self.liability_analyzer.analyze_liability(
            documents, consolidated_facts, gaps, conflicts, risks
        )
        print(f"  Preliminary Liability Assessment: {liability_assessment.recommended_liability} ({liability_assessment.confidence_level} confidence)")
        
        # FR-7: Generate Dossier
        print(f"[FR-7] Generating dossier...")
        dossier = self.dossier_generator.generate_dossier(
            claim_id=claim_id,
            documents=documents,
            facts=consolidated_facts,
            readiness_index=readiness_index,
            liability_assessment=liability_assessment,
            gaps=gaps,
            conflicts=conflicts,
            risks=risks,
            recommendations=recommendations,
            document_summaries=document_summaries
        )
        
        print(f"  Dossier generated successfully")
        
        return dossier
    
    def export_dossier(self, dossier: ClaimDossier, output_path: str):
        """Export dossier to file."""
        self.dossier_generator.export_dossier(dossier, output_path)
