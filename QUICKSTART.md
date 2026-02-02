# LiabilityIQ MVP - Quick Start Guide

## Setup

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Verify Structure**
   Ensure you have the following directories:
   - `src/` - Source code
   - `data/bed/` - Baseline Expectations Documents
   - `data/synthetic/` - Generated synthetic claims (created automatically)
   - `output/` - Generated dossiers (created automatically)
   - `config/` - Configuration files

## Running the Demo

Simply run:
```bash
python demo.py
```

This will:
1. Generate 3 synthetic motor claims with realistic documents
2. Process each claim through the full LiabilityIQ pipeline
3. Generate comprehensive dossiers in Markdown format
4. Display a summary report

## Output

After running, you'll find:
- **Synthetic Claims**: `data/synthetic/CLM-*.json`
- **Dossiers**: `output/dossier_CLM-*.md`

Each dossier contains:
- Executive Summary with Readiness Index
- Scoring Dashboard (requirement-by-requirement)
- Master Timeline
- Consolidated Facts
- Gaps, Conflicts, and Risks identified
- Recommended Next Steps
- Document Summaries

## Understanding the Output

### Readiness Index
- **High (80-100)**: Claim is well-documented and ready for assessment
- **Medium (60-79)**: Some gaps or issues, but generally ready
- **Low (<60)**: Significant issues that need addressing

### Severity Levels
- **High**: Critical issues that must be resolved
- **Medium**: Important issues that should be addressed
- **Low**: Minor issues or observations

## Customization

### Generate More Claims
Edit `demo.py` and change `num_claims = 3` to your desired number.

### Modify BED Requirements
Edit `data/bed/motor_claims_bed.yaml` to adjust expectations and scoring criteria.

### Change Output Format
Edit `config/config.yaml` to change `dossier_format` (currently "markdown").

## Architecture

The system follows the 7 Functional Requirements (FR-1 through FR-7):

1. **FR-1**: Document Retrieval
2. **FR-2**: Normalization & Classification  
3. **FR-3**: Summarization & Fact Extraction
4. **FR-4**: BED Cross-Check
5. **FR-5**: Risk, Gap & Conflict Detection
6. **FR-6**: Recommendations & Next Steps
7. **FR-7**: Output & Presentation

## Next Steps

- Review generated dossiers to understand the analysis
- Modify synthetic data generators to create different scenarios
- Adjust BED requirements to match your organization's standards
- Extend the system with additional document types or analysis rules
