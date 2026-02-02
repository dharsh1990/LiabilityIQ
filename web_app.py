"""
Flask web application for LiabilityIQ with ClaimCenter-style interface.
"""
import os
import json
import glob
from flask import Flask, render_template_string, send_from_directory, jsonify, redirect, url_for, request
from datetime import datetime
import yaml

from src.liability_processor import LiabilityProcessor
from src.data_generators.synthetic_claim_generator import SyntheticClaimGenerator
from src.document_processing.document_retriever import DocumentRetriever
from src.output.claimcenter_html_generator import ClaimCenterHTMLGenerator
from flask import send_file
from src.analysis.bed_checker import BEDChecker

app = Flask(__name__)
app.config['SECRET_KEY'] = 'liabilityiq-mvp-secret-key'

# In-memory storage for serverless platforms (Vercel)
# On Vercel, filesystem is read-only, so we store claims in memory
_in_memory_claims = {}
_in_memory_dossiers = {}
_in_memory_pdfs = {}  # claim_id -> {document_id -> pdf_bytes}

# Initialize processors
processor = LiabilityProcessor()
claim_generator = SyntheticClaimGenerator(generate_pdfs=True)  # Enable PDF generation
document_retriever = DocumentRetriever()
html_generator = ClaimCenterHTMLGenerator()

# Ensure directories exist (with error handling for read-only filesystems)
try:
    os.makedirs("data/synthetic", exist_ok=True)
    os.makedirs("data/documents", exist_ok=True)
    os.makedirs("output", exist_ok=True)
except (OSError, PermissionError):
    # On Vercel/serverless, directories may be read-only or not writable
    # This is okay - we'll handle it gracefully
    pass


@app.route('/')
def index():
    """Main dashboard showing available claims."""
    claims = []
    
    # Check in-memory storage first (for serverless/Vercel)
    for claim_id, claim_data in _in_memory_claims.items():
            # Check if dossier exists in memory
            has_dossier = claim_id in _in_memory_dossiers
            
            # Parse and format incident date
            incident_date_str = claim_data.get("incident_date", "Unknown")
            if incident_date_str != "Unknown":
                try:
                    from datetime import datetime
                    incident_dt = datetime.fromisoformat(incident_date_str)
                    incident_date_formatted = incident_dt.strftime("%Y-%m-%d %H:%M")
                except:
                    incident_date_formatted = incident_date_str
            else:
                incident_date_formatted = "Unknown"
            
            # Extract incident type and documentation quality from claim data
            incident_type = claim_data.get("incident_type", "Unknown")
            documentation_quality = claim_data.get("metadata", {}).get("documentation_quality", "Unknown")
            
            # Fallback: try to extract from FNOL if not in metadata
            if incident_type == "Unknown":
                for doc in claim_data.get("documents", []):
                    if doc.get("document_type") == "FNOL":
                        content = doc.get("content", "")
                        for line in content.split("\n"):
                            if "Type:" in line:
                                incident_type = line.split("Type:")[-1].strip()
                                break
                        break
            
            claims.append({
                "claim_id": claim_id,
                "incident_date": incident_date_formatted,
                "incident_date_raw": incident_date_str,
                "incident_type": incident_type,
                "documentation_quality": documentation_quality,
                "document_count": len(claim_data.get("documents", [])),
                "has_dossier": has_dossier,
                "dossier_url": f"/dossier/{claim_id}" if has_dossier else None
            })
    
    # Also check file system (for local development)
    try:
        claim_files = glob.glob("data/synthetic/CLM-*.json")
        for claim_file in claim_files:
            claim_id_from_file = os.path.basename(claim_file).replace('.json', '')
            # Skip if already in memory
            if claim_id_from_file in _in_memory_claims:
                continue
            
            try:
                with open(claim_file, 'r') as f:
                    claim_data = json.load(f)
                    claim_id = claim_data["claim_id"]
                    
                    # Check if HTML dossier exists (in memory or on disk)
                    has_dossier = claim_id in _in_memory_dossiers
                    if not has_dossier:
                        html_path = f"output/dossier_{claim_id}.html"
                        has_dossier = os.path.exists(html_path)
                    
                    # Parse and format incident date
                    incident_date_str = claim_data.get("incident_date", "Unknown")
                    if incident_date_str != "Unknown":
                        try:
                            from datetime import datetime
                            incident_dt = datetime.fromisoformat(incident_date_str)
                            incident_date_formatted = incident_dt.strftime("%Y-%m-%d %H:%M")
                        except:
                            incident_date_formatted = incident_date_str
                    else:
                        incident_date_formatted = "Unknown"
                    
                    # Extract incident type and documentation quality
                    incident_type = claim_data.get("incident_type", "Unknown")
                    documentation_quality = claim_data.get("metadata", {}).get("documentation_quality", "Unknown")
                    
                    # Fallback: try to extract from FNOL
                    if incident_type == "Unknown":
                        for doc in claim_data.get("documents", []):
                            if doc.get("document_type") == "FNOL":
                                content = doc.get("content", "")
                                for line in content.split("\n"):
                                    if "Type:" in line:
                                        incident_type = line.split("Type:")[-1].strip()
                                        break
                                break
                    
                    claims.append({
                        "claim_id": claim_id,
                        "incident_date": incident_date_formatted,
                        "incident_date_raw": incident_date_str,
                        "incident_type": incident_type,
                        "documentation_quality": documentation_quality,
                        "document_count": len(claim_data.get("documents", [])),
                        "has_dossier": has_dossier,
                        "dossier_url": f"/dossier/{claim_id}" if has_dossier else None
                    })
            except (OSError, PermissionError, json.JSONDecodeError):
                # Skip files that can't be read
                continue
    except (OSError, PermissionError):
        # File system may not be accessible
        pass
    
    # Sort by claim ID
    claims.sort(key=lambda x: x["claim_id"])
    
    dashboard_html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>LiabilityIQ Dashboard | ClaimCenter</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background-color: #f5f5f5;
            }
            .cc-header {
                background: linear-gradient(to bottom, #1e3a5f 0%, #2a4a6f 100%);
                color: white;
                padding: 16px 24px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .cc-header h1 {
                font-size: 24px;
                font-weight: 600;
            }
            .cc-content {
                max-width: 1400px;
                margin: 20px auto;
                padding: 0 20px;
            }
            .cc-panel {
                background: white;
                border: 1px solid #ddd;
                border-radius: 4px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.05);
                margin-bottom: 20px;
            }
            .cc-panel-header {
                background: linear-gradient(to bottom, #f8f9fa 0%, #e9ecef 100%);
                padding: 12px 16px;
                border-bottom: 1px solid #ddd;
                font-weight: 600;
                font-size: 14px;
                color: #1e3a5f;
            }
            .cc-panel-body {
                padding: 16px;
            }
            .claims-table {
                width: 100%;
                border-collapse: collapse;
            }
            .claims-table th {
                background: #f8f9fa;
                padding: 10px 12px;
                text-align: left;
                font-weight: 600;
                color: #1e3a5f;
                border-bottom: 2px solid #ddd;
                font-size: 12px;
                text-transform: uppercase;
            }
            .claims-table td {
                padding: 12px;
                border-bottom: 1px solid #eee;
            }
            .claims-table tr:hover {
                background-color: #f8f9fa;
            }
            .cc-button {
                padding: 6px 12px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
                font-weight: 500;
                cursor: pointer;
                text-decoration: none;
                display: inline-block;
            }
            .cc-button-primary {
                background: #1e3a5f;
                color: white;
            }
            .cc-button-primary:hover {
                background: #2a4a6f;
            }
            .cc-button-secondary {
                background: #6c757d;
                color: white;
            }
            .cc-button-secondary:hover {
                background: #5a6268;
            }
            .action-buttons {
                display: flex;
                gap: 8px;
            }
            .empty-state {
                text-align: center;
                padding: 40px;
                color: #666;
            }
        </style>
    </head>
    <body>
        <div class="cc-header">
            <h1>LiabilityIQ Dashboard</h1>
            <p style="margin-top: 8px; opacity: 0.9; font-size: 14px;">Motor Segment Liability Determination</p>
        </div>
        <div class="cc-content">
            <div class="cc-panel">
                <div class="cc-panel-header">Available Claims</div>
                <div class="cc-panel-body">
                    {% if claims %}
                    <table class="claims-table">
                        <thead>
                            <tr>
                                <th>Claim ID</th>
                                <th>Incident Type</th>
                                <th>Incident Date</th>
                                <th>Documents</th>
                                <th>Documentation</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for claim in claims %}
                            <tr>
                                <td><strong>{{ claim.claim_id }}</strong></td>
                                <td>
                                    <span style="font-size: 13px;">{{ claim.incident_type }}</span>
                                </td>
                                <td>{{ claim.incident_date }}</td>
                                <td>{{ claim.document_count }} documents</td>
                                <td>
                                    {% if claim.documentation_quality == 'excellent' %}
                                    <span style="color: #28a745; font-weight: 500; font-size: 12px;">Excellent</span>
                                    {% elif claim.documentation_quality == 'good' %}
                                    <span style="color: #17a2b8; font-weight: 500; font-size: 12px;">Good</span>
                                    {% elif claim.documentation_quality == 'fair' %}
                                    <span style="color: #ffc107; font-weight: 500; font-size: 12px;">Fair</span>
                                    {% elif claim.documentation_quality == 'poor' %}
                                    <span style="color: #dc3545; font-weight: 500; font-size: 12px;">Poor</span>
                                    {% else %}
                                    <span style="color: #6c757d; font-size: 12px;">—</span>
                                    {% endif %}
                                </td>
                                <td>
                                    {% if claim.has_dossier %}
                                    <span style="color: #28a745; font-weight: 600; font-size: 12px;">Processed</span>
                                    {% else %}
                                    <span style="color: #6c757d; font-size: 12px;">Pending</span>
                                    {% endif %}
                                </td>
                                <td>
                                    <div class="action-buttons">
                                        <a href="/documents/{{ claim.claim_id }}" class="cc-button cc-button-secondary">View Documents</a>
                                        {% if claim.has_dossier %}
                                        <a href="{{ claim.dossier_url }}" class="cc-button cc-button-primary">View Dossier</a>
                                        {% else %}
                                        <a href="/process/{{ claim.claim_id }}" class="cc-button cc-button-primary">Process</a>
                                        {% endif %}
                                    </div>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                    {% else %}
                    <div class="empty-state">
                        <p style="font-size: 18px; margin-bottom: 8px;">No claims found</p>
                        <p>Generate synthetic claims to get started.</p>
                        <a href="/generate" class="cc-button cc-button-primary" style="margin-top: 16px;">Generate Sample Claims</a>
                    </div>
                    {% endif %}
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">Quick Actions</div>
                <div class="cc-panel-body">
                    <a href="/generate" class="cc-button cc-button-primary">Generate Sample Claims</a>
                    <a href="/bed" class="cc-button cc-button-secondary" style="margin-left: 8px;">View/Edit BED</a>
                    <a href="/api/claims" class="cc-button cc-button-secondary" style="margin-left: 8px;">View API</a>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    
    return render_template_string(dashboard_html, claims=claims)


@app.route('/generate')
def generate_claims():
    """Generate sample synthetic claims with varied documentation quality."""
    num_claims = 5
    
    # Vary documentation quality for realism
    quality_levels = ['excellent', 'good', 'good', 'fair', 'poor']
    
    for i in range(num_claims):
        # Generate pre-adjudication claims (no repair quotes) with varied quality
        documentation_quality = quality_levels[i % len(quality_levels)]
        claim_data = claim_generator.generate_full_claim(
            include_optional=True, 
            pre_adjudication=True,
            documentation_quality=documentation_quality
        )
        claim_id = claim_data["claim_id"]
        incident_date = claim_data.get("incident_date")
        
        # Save claim documents with incident date
        from src.models import Document
        documents = []
        for doc_data in claim_data["documents"]:
            doc = Document(**doc_data)
            documents.append(doc)
        
        # Extract incident type from claim data (already included in return)
        incident_type = claim_data.get("incident_type", None)
        
        # Save with incident date and metadata
        from datetime import datetime
        claim_file = os.path.join("data/synthetic", f"{claim_id}.json")
        claim_save_data = {
            "claim_id": claim_id,
            "incident_date": incident_date,
            "incident_type": incident_type,
            "metadata": {
                "documentation_quality": documentation_quality,
                "generated_at": datetime.now().isoformat()
            },
            "documents": [doc.model_dump(mode='json') for doc in documents]
        }
        
        # Try to save to disk first (for local development)
        try:
            os.makedirs(os.path.dirname(claim_file), exist_ok=True)
            with open(claim_file, 'w') as f:
                json.dump(claim_save_data, f, indent=2, default=str)
        except (OSError, PermissionError) as e:
            # On Vercel/serverless, filesystem is read-only
            # Store in memory instead
            print(f"Info: Using in-memory storage (read-only filesystem): {e}")
        
        # Always store in memory (works for both local and serverless)
        _in_memory_claims[claim_id] = claim_save_data
        
        # Store PDFs in memory from the PDF generator's cache
        if claim_id not in _in_memory_pdfs:
            _in_memory_pdfs[claim_id] = {}
        
        # Extract PDFs from the generator's cache
        if hasattr(claim_generator, 'pdf_generator') and claim_generator.pdf_generator:
            if hasattr(claim_generator.pdf_generator, '_pdf_cache'):
                for cache_key, pdf_bytes in claim_generator.pdf_generator._pdf_cache.items():
                    if cache_key.startswith(f"{claim_id}:"):
                        doc_id = cache_key.split(":", 1)[1]
                        _in_memory_pdfs[claim_id][doc_id] = pdf_bytes
        
        # Also try to get PDFs directly from documents if they have file_path
        for doc in documents:
            if doc.file_path and doc.file_path.startswith("memory:"):
                # PDF is already in generator cache, extract it
                if hasattr(claim_generator, 'pdf_generator') and claim_generator.pdf_generator:
                    pdf_bytes = claim_generator.pdf_generator.get_pdf_bytes(claim_id, doc.document_id)
                    if pdf_bytes:
                        _in_memory_pdfs[claim_id][doc.document_id] = pdf_bytes
    
    return redirect(url_for('index'))


@app.route('/pdf/<claim_id>/<document_id>')
def serve_pdf(claim_id, document_id):
    """Serve PDF file for a document."""
    # Check in-memory storage first (for serverless/Vercel)
    if claim_id in _in_memory_pdfs and document_id in _in_memory_pdfs[claim_id]:
        from flask import Response
        pdf_bytes = _in_memory_pdfs[claim_id][document_id]
        return Response(pdf_bytes, mimetype='application/pdf')
    
    # Try PDF generator cache
    if hasattr(claim_generator.pdf_generator, 'get_pdf_bytes'):
        pdf_bytes = claim_generator.pdf_generator.get_pdf_bytes(claim_id, document_id)
        if pdf_bytes:
            from flask import Response
            return Response(pdf_bytes, mimetype='application/pdf')
    
    # Fall back to file system (for local development)
    from src.utils.pdf_generator import PDFGenerator
    pdf_gen = PDFGenerator()
    pdf_path = pdf_gen.get_pdf_path(claim_id, document_id)
    
    if pdf_path and pdf_path.startswith("memory:"):
        # Extract from generator cache
        pdf_bytes = pdf_gen.get_pdf_bytes(claim_id, document_id)
        if pdf_bytes:
            from flask import Response
            return Response(pdf_bytes, mimetype='application/pdf')
    elif pdf_path and os.path.exists(pdf_path):
        return send_file(pdf_path, mimetype='application/pdf', as_attachment=False)
    
    return f"PDF not found for document {document_id}", 404


@app.route('/documents/<claim_id>')
def view_documents(claim_id):
    """View all documents for a claim before processing."""
    from src.utils.pdf_generator import PDFGenerator
    pdf_generator = PDFGenerator()
    
    # Try in-memory storage first
    claim_data = None
    if claim_id in _in_memory_claims:
        claim_data = _in_memory_claims[claim_id]
    
    # Fall back to file system
    if claim_data is None:
        claim_file = os.path.join("data/synthetic", f"{claim_id}.json")
        if os.path.exists(claim_file):
            try:
                with open(claim_file, 'r') as f:
                    claim_data = json.load(f)
            except (OSError, PermissionError, json.JSONDecodeError):
                return f"Error loading claim {claim_id}", 404
        else:
            return f"Claim {claim_id} not found", 404
    
    # Parse incident date
    incident_date_str = claim_data.get("incident_date", "Unknown")
    if incident_date_str != "Unknown":
        try:
            from datetime import datetime
            incident_dt = datetime.fromisoformat(incident_date_str)
            incident_date_formatted = incident_dt.strftime("%B %d, %Y at %I:%M %p")
        except:
            incident_date_formatted = incident_date_str
    else:
        incident_date_formatted = "Unknown"
    
    # Load documents
    documents = []
    for doc_data in claim_data.get("documents", []):
        try:
            from src.models import Document
            from datetime import datetime
            
            # Handle datetime conversion
            if isinstance(doc_data.get("created_date"), str):
                doc_data["created_date"] = datetime.fromisoformat(doc_data["created_date"])
            if isinstance(doc_data.get("received_date"), str):
                doc_data["received_date"] = datetime.fromisoformat(doc_data["received_date"])
            
            doc = Document(**doc_data)
            
            # Check if PDF exists in memory or on disk
            pdf_exists = False
            if claim_id in _in_memory_pdfs and doc.document_id in _in_memory_pdfs[claim_id]:
                doc.file_path = f"memory:{claim_id}:{doc.document_id}"
                pdf_exists = True
            elif doc.file_path:
                # Check if file_path is valid
                if doc.file_path.startswith("memory:"):
                    pdf_exists = True
                elif os.path.exists(doc.file_path):
                    pdf_exists = True
            else:
                # Try to find PDF via generator
                pdf_path = pdf_generator.get_pdf_path(claim_id, doc.document_id)
                if pdf_path:
                    doc.file_path = pdf_path
                    pdf_exists = True
            
            documents.append(doc)
        except Exception as e:
            print(f"Warning: Error loading document {doc_data.get('document_id', 'unknown')}: {e}")
            continue
    
    # Sort by created date
    documents.sort(key=lambda x: x.created_date)
    
    documents_html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Documents - {claim_id} | ClaimCenter</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background-color: #f5f5f5;
            }}
            .cc-header {{
                background: linear-gradient(to bottom, #1e3a5f 0%, #2a4a6f 100%);
                color: white;
                padding: 16px 24px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            .cc-header h1 {{
                font-size: 24px;
                font-weight: 600;
            }}
            .cc-content {{
                max-width: 1400px;
                margin: 20px auto;
                padding: 20px;
            }}
            .cc-panel {{
                background: white;
                border: 1px solid #ddd;
                border-radius: 4px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.05);
                margin-bottom: 20px;
            }}
            .cc-panel-header {{
                background: linear-gradient(to bottom, #f8f9fa 0%, #e9ecef 100%);
                padding: 12px 16px;
                border-bottom: 1px solid #ddd;
                font-weight: 600;
                font-size: 14px;
                color: #1e3a5f;
            }}
            .cc-panel-body {{
                padding: 16px;
            }}
            .claim-info {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 16px;
                margin-bottom: 20px;
            }}
            .info-item {{
                padding: 12px;
                background: #f8f9fa;
                border-radius: 4px;
                border-left: 3px solid #1e3a5f;
            }}
            .info-label {{
                font-size: 11px;
                color: #666;
                text-transform: uppercase;
                margin-bottom: 4px;
            }}
            .info-value {{
                font-size: 14px;
                font-weight: 600;
                color: #1e3a5f;
            }}
            .document-card {{
                border: 1px solid #ddd;
                border-radius: 4px;
                margin-bottom: 16px;
                overflow: hidden;
            }}
            .document-header {{
                background: #f8f9fa;
                padding: 12px 16px;
                border-bottom: 1px solid #ddd;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }}
            .document-title {{
                font-weight: 600;
                color: #1e3a5f;
            }}
            .document-meta {{
                font-size: 12px;
                color: #666;
            }}
            .document-body {{
                padding: 16px;
            }}
            .document-content {{
                background: #f8f9fa;
                padding: 12px;
                border-radius: 4px;
                font-family: 'Courier New', monospace;
                font-size: 12px;
                white-space: pre-wrap;
                max-height: 400px;
                overflow-y: auto;
                border: 1px solid #e0e0e0;
            }}
            .cc-button {{
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
                font-weight: 500;
                cursor: pointer;
                text-decoration: none;
                display: inline-block;
                margin-right: 8px;
            }}
            .cc-button-primary {{
                background: #1e3a5f;
                color: white;
            }}
            .cc-button-primary:hover {{
                background: #2a4a6f;
            }}
            .cc-button-secondary {{
                background: #6c757d;
                color: white;
            }}
            .cc-button-secondary:hover {{
                background: #5a6268;
            }}
            .action-bar {{
                margin-bottom: 20px;
                padding: 16px;
                background: white;
                border-radius: 4px;
                border: 1px solid #ddd;
            }}
        </style>
    </head>
    <body>
        <div class="cc-header">
            <h1>📄 Documents - {claim_id}</h1>
            <p style="margin-top: 8px; opacity: 0.9; font-size: 14px;">Review documents before processing</p>
        </div>
        <div class="cc-content">
            <div class="action-bar">
                <a href="/" class="cc-button cc-button-secondary">← Back to Dashboard</a>
                <a href="/process/{claim_id}" class="cc-button cc-button-primary">Process Claim</a>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">Claim Information</div>
                <div class="cc-panel-body">
                    <div class="claim-info">
                        <div class="info-item">
                            <div class="info-label">Claim ID</div>
                            <div class="info-value">{claim_id}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">Incident Date</div>
                            <div class="info-value">{incident_date_formatted}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">Total Documents</div>
                            <div class="info-value">{len(documents)} documents</div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">Documents ({len(documents)})</div>
                <div class="cc-panel-body">
"""
    
    for doc in documents:
        doc_date = doc.created_date.strftime("%Y-%m-%d %H:%M")
        # Check if PDF exists
        pdf_exists = doc.file_path or pdf_generator.get_pdf_path(claim_id, doc.document_id)
        
        documents_html += f"""
                    <div class="document-card">
                        <div class="document-header">
                            <div>
                                <div class="document-title">{doc.document_type.value}</div>
                                <div class="document-meta">{doc.title} • Created: {doc_date}</div>
                            </div>
                            <div class="document-meta">
                                Source: {doc.source} • Pages: {doc.page_count}
                                {' • <span style="color: #28a745;">PDF Available</span>' if pdf_exists else ''}
                            </div>
                        </div>
                        <div class="document-body">
                            {f'<a href="/pdf/{claim_id}/{doc.document_id}" target="_blank" class="cc-button cc-button-primary" style="margin-bottom: 12px;">📄 View PDF</a>' if pdf_exists else '<p style="color: #666; font-size: 12px; margin-bottom: 12px;">PDF not available</p>'}
                            <details>
                                <summary style="cursor: pointer; color: #1e3a5f; font-weight: 600; margin-bottom: 8px;">View Text Content</summary>
                                <div class="document-content" style="margin-top: 12px;">{doc.content}</div>
                            </details>
                        </div>
                    </div>
"""
    
    documents_html += """
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    
    return documents_html


@app.route('/process/<claim_id>')
def process_claim_page(claim_id):
    """Show professional processing page."""
    # Verify claim exists
    claim_exists = False
    if claim_id in _in_memory_claims:
        claim_exists = True
    else:
        claim_file = os.path.join("data/synthetic", f"{claim_id}.json")
        if os.path.exists(claim_file):
            claim_exists = True
    
    if not claim_exists:
        return f"Claim {claim_id} not found", 404
    
    processing_html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Processing Claim {{ claim_id }} | ClaimCenter</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background-color: #f5f5f5;
                color: #333;
            }
            .cc-header {
                background: linear-gradient(to bottom, #1e3a5f 0%, #2a4a6f 100%);
                color: white;
                padding: 16px 24px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .cc-header h1 {
                font-size: 20px;
                font-weight: 600;
            }
            .cc-content {
                max-width: 1200px;
                margin: 20px auto;
                padding: 20px;
            }
            .processing-container {
                background: white;
                border: 1px solid #ddd;
                border-radius: 4px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.05);
            }
            .processing-header {
                background: linear-gradient(to bottom, #f8f9fa 0%, #e9ecef 100%);
                padding: 16px 20px;
                border-bottom: 1px solid #ddd;
            }
            .processing-header h2 {
                font-size: 16px;
                font-weight: 600;
                color: #1e3a5f;
                margin-bottom: 4px;
            }
            .processing-header p {
                font-size: 13px;
                color: #666;
            }
            .processing-body {
                padding: 24px;
            }
            .processing-steps {
                list-style: none;
                padding: 0;
            }
            .processing-step {
                padding: 14px 16px;
                margin-bottom: 8px;
                border-left: 3px solid #ddd;
                background: #f8f9fa;
                border-radius: 2px;
                transition: all 0.2s;
                display: flex;
                align-items: center;
                gap: 12px;
            }
            .processing-step.active {
                border-left-color: #1e3a5f;
                background: #f0f4f8;
            }
            .processing-step.completed {
                border-left-color: #28a745;
                background: #f0f9f4;
            }
            .step-status {
                width: 20px;
                height: 20px;
                border-radius: 50%;
                background: #ddd;
                flex-shrink: 0;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 11px;
                font-weight: 600;
                color: white;
            }
            .processing-step.active .step-status {
                background: #1e3a5f;
            }
            .processing-step.completed .step-status {
                background: #28a745;
            }
            .step-content {
                flex: 1;
            }
            .step-title {
                font-weight: 600;
                font-size: 14px;
                color: #1e3a5f;
                margin-bottom: 2px;
            }
            .step-message {
                font-size: 12px;
                color: #666;
            }
            .progress-section {
                margin-top: 24px;
                padding-top: 24px;
                border-top: 1px solid #e0e0e0;
            }
            .progress-label {
                font-size: 12px;
                color: #666;
                margin-bottom: 8px;
                display: flex;
                justify-content: space-between;
            }
            .progress-bar {
                height: 4px;
                background: #e0e0e0;
                border-radius: 2px;
                overflow: hidden;
            }
            .progress-fill {
                height: 100%;
                background: #1e3a5f;
                width: 0%;
                transition: width 0.3s;
            }
            .status-message {
                margin-top: 16px;
                font-size: 13px;
                color: #666;
                font-style: italic;
            }
        </style>
    </head>
    <body>
        <div class="cc-header">
            <h1>Claim Processing</h1>
            <p style="margin-top: 4px; opacity: 0.9; font-size: 13px;">Claim {{ claim_id }} - Liability Determination Analysis</p>
        </div>
        <div class="cc-content">
            <div class="processing-container">
                <div class="processing-header">
                    <h2>Processing Claim {{ claim_id }}</h2>
                    <p>Automated document analysis and liability assessment in progress</p>
                </div>
                <div class="processing-body">
                    <ul class="processing-steps" id="steps">
                        <li class="processing-step active" id="step-1">
                            <div class="step-status">1</div>
                            <div class="step-content">
                                <div class="step-title">Document Retrieval</div>
                                <div class="step-message">Loading claim documents from repository</div>
                            </div>
                        </li>
                        <li class="processing-step" id="step-2">
                            <div class="step-status">2</div>
                            <div class="step-content">
                                <div class="step-title">Document Normalization & Classification</div>
                                <div class="step-message">Categorizing and standardizing document formats</div>
                            </div>
                        </li>
                        <li class="processing-step" id="step-3">
                            <div class="step-status">3</div>
                            <div class="step-content">
                                <div class="step-title">Content Analysis & Fact Extraction</div>
                                <div class="step-message">Extracting key information and entities using automated analysis</div>
                            </div>
                        </li>
                        <li class="processing-step" id="step-4">
                            <div class="step-status">4</div>
                            <div class="step-content">
                                <div class="step-title">Baseline Expectations Validation</div>
                                <div class="step-message">Cross-checking against requirement standards</div>
                            </div>
                        </li>
                        <li class="processing-step" id="step-5">
                            <div class="step-status">5</div>
                            <div class="step-content">
                                <div class="step-title">Risk & Gap Analysis</div>
                                <div class="step-message">Identifying documentation gaps, conflicts, and risk indicators</div>
                            </div>
                        </li>
                        <li class="processing-step" id="step-6">
                            <div class="step-status">6</div>
                            <div class="step-content">
                                <div class="step-title">Recommendation Generation</div>
                                <div class="step-message">Compiling actionable next steps and decision guidance</div>
                            </div>
                        </li>
                        <li class="processing-step" id="step-7">
                            <div class="step-status">7</div>
                            <div class="step-content">
                                <div class="step-title">Dossier Compilation</div>
                                <div class="step-message">Generating comprehensive assessment report</div>
                            </div>
                        </li>
                    </ul>
                    
                    <div class="progress-section">
                        <div class="progress-label">
                            <span>Processing Progress</span>
                            <span id="progress-text">0%</span>
                        </div>
                        <div class="progress-bar">
                            <div class="progress-fill" id="progress"></div>
                        </div>
                        <div class="status-message" id="status">Initializing claim processing...</div>
                    </div>
                </div>
            </div>
        </div>
        
        <script>
            const steps = [
                {id: 'step-1', title: 'Document Retrieval', message: 'Loading claim documents from repository'},
                {id: 'step-2', title: 'Document Normalization & Classification', message: 'Categorizing and standardizing document formats'},
                {id: 'step-3', title: 'Content Analysis & Fact Extraction', message: 'Extracting key information and entities using automated analysis'},
                {id: 'step-4', title: 'Baseline Expectations Validation', message: 'Cross-checking against requirement standards'},
                {id: 'step-5', title: 'Risk & Gap Analysis', message: 'Identifying documentation gaps, conflicts, and risk indicators'},
                {id: 'step-6', title: 'Recommendation Generation', message: 'Compiling actionable next steps and decision guidance'},
                {id: 'step-7', title: 'Dossier Compilation', message: 'Generating comprehensive assessment report'}
            ];
            
            function updateStep(stepIndex) {
                // Mark previous steps as completed
                for (let i = 0; i < stepIndex; i++) {
                    const step = document.getElementById(steps[i].id);
                    step.classList.remove('active');
                    step.classList.add('completed');
                    step.querySelector('.step-status').textContent = '✓';
                }
                
                // Update current step
                if (stepIndex < steps.length) {
                    const currentStepEl = document.getElementById(steps[stepIndex].id);
                    currentStepEl.classList.remove('completed');
                    currentStepEl.classList.add('active');
                    currentStepEl.querySelector('.step-status').textContent = stepIndex + 1;
                }
                
                // Update progress
                const progress = ((stepIndex + 1) / steps.length) * 100;
                document.getElementById('progress').style.width = progress + '%';
                document.getElementById('progress-text').textContent = Math.round(progress) + '%';
                
                // Update status
                if (stepIndex < steps.length) {
                    document.getElementById('status').textContent = steps[stepIndex].message + '...';
                } else {
                    document.getElementById('status').textContent = 'Processing complete. Redirecting to dossier view...';
                }
            }
            
            // Start showing progress immediately
            let stepIndex = 0;
            const progressInterval = setInterval(() => {
                if (stepIndex < steps.length) {
                    updateStep(stepIndex);
                    stepIndex++;
                }
            }, 3000); // Update every 3 seconds
            
            // Start processing with timeout
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 120000); // 2 minute timeout
            
            fetch('/api/process/{{ claim_id }}', { 
                signal: controller.signal,
                headers: {
                    'Content-Type': 'application/json'
                }
            })
                .then(response => {
                    clearTimeout(timeoutId);
                    clearInterval(progressInterval);
                    
                    if (!response.ok) {
                        return response.text().then(text => {
                            try {
                                const err = JSON.parse(text);
                                return Promise.reject(new Error(err.message || 'Processing failed'));
                            } catch {
                                return Promise.reject(new Error(text || 'Processing failed'));
                            }
                        });
                    }
                    return response.json();
                })
                .then(data => {
                    clearInterval(progressInterval);
                    
                    if (data.status === 'complete') {
                        // Mark all steps as completed
                        for (let i = 0; i < steps.length; i++) {
                            updateStep(i);
                        }
                        setTimeout(() => {
                            updateStep(steps.length);
                        }, 500);
                        
                        // Redirect to dossier
                        setTimeout(() => {
                            window.location.href = '/dossier/{{ claim_id }}';
                        }, 2000);
                    } else if (data.status === 'error') {
                        document.getElementById('status').textContent = 'Error: ' + data.message;
                        document.getElementById('status').style.color = '#dc3545';
                        document.getElementById('status').style.fontStyle = 'normal';
                    } else {
                        // If we get here, mark all steps complete and redirect
                        for (let i = 0; i < steps.length; i++) {
                            updateStep(i);
                        }
                        setTimeout(() => {
                            window.location.href = '/dossier/{{ claim_id }}';
                        }, 2000);
                    }
                })
                .catch(error => {
                    clearInterval(progressInterval);
                    clearTimeout(timeoutId);
                    
                    console.error('Processing error:', error);
                    let errorMsg = 'Error processing claim';
                    if (error.name === 'AbortError') {
                        errorMsg = 'Processing timed out. The claim may still be processing. Please check back in a moment or try refreshing.';
                    } else if (error.message) {
                        errorMsg = 'Error: ' + error.message;
                    }
                    
                    document.getElementById('status').textContent = errorMsg;
                    document.getElementById('status').style.color = '#dc3545';
                    document.getElementById('status').style.fontStyle = 'normal';
                    
                    // Add retry button
                    const retryBtn = document.createElement('button');
                    retryBtn.textContent = 'Retry';
                    retryBtn.className = 'cc-button cc-button-primary';
                    retryBtn.style.marginTop = '12px';
                    retryBtn.onclick = () => {
                        window.location.reload();
                    };
                    document.getElementById('status').parentElement.appendChild(retryBtn);
                });
        </script>
    </body>
    </html>
    """
    
    return render_template_string(processing_html, claim_id=claim_id)


@app.route('/api/process/<claim_id>')
def process_claim(claim_id):
    """API endpoint to process a claim."""
    try:
        # Process the claim synchronously (Vercel serverless functions have time limits)
        print(f"[API] Processing claim {claim_id}...")
        
        # Verify claim exists first
        claim_exists = False
        if claim_id in _in_memory_claims:
            claim_exists = True
        else:
            claim_file = os.path.join("data/synthetic", f"{claim_id}.json")
            if os.path.exists(claim_file):
                claim_exists = True
        
        if not claim_exists:
            return jsonify({
                "status": "error",
                "claim_id": claim_id,
                "message": f"Claim {claim_id} not found"
            }), 404
        
        dossier = processor.process_claim(claim_id)
        
        # Generate HTML dossier
        print(f"[API] Generating HTML dossier for {claim_id}...")
        html_content = html_generator.generate_html(dossier)
        
        # Store in memory (works for both local and serverless)
        _in_memory_dossiers[claim_id] = html_content
        
        # Try to save to disk (for local development)
        html_path = f"output/dossier_{claim_id}.html"
        try:
            os.makedirs(os.path.dirname(html_path), exist_ok=True)
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
        except (OSError, PermissionError):
            # On Vercel/serverless, filesystem is read-only - already stored in memory
            pass
        
        print(f"[API] Successfully processed claim {claim_id}")
        return jsonify({
            "status": "complete",
            "claim_id": claim_id,
            "message": "Processing complete",
            "dossier_url": f"/dossier/{claim_id}"
        })
    except Exception as e:
        import traceback
        error_msg = str(e)
        traceback.print_exc()
        print(f"[API] Error processing claim {claim_id}: {error_msg}")
        
        # Return detailed error for debugging
        error_details = {
            "status": "error",
            "claim_id": claim_id,
            "message": f"Error processing claim: {error_msg}",
            "error_type": type(e).__name__
        }
        
        # Include traceback in development mode only
        if os.getenv('FLASK_ENV') == 'development':
            import traceback as tb
            error_details["traceback"] = tb.format_exc()
        
        return jsonify(error_details), 500


@app.route('/dossier/<claim_id>')
def view_dossier(claim_id):
    """View a claim dossier."""
    # Check in-memory storage first
    if claim_id in _in_memory_dossiers:
        return _in_memory_dossiers[claim_id]
    
    # Try to read from file system (for local development)
    html_path = f"output/dossier_{claim_id}.html"
    if os.path.exists(html_path):
        try:
            with open(html_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
                # Cache in memory
                _in_memory_dossiers[claim_id] = html_content
                return html_content
        except (OSError, PermissionError):
            pass  # Fall through to regenerate
    
    # Process the claim and generate HTML
    try:
        print(f"[Dossier] Processing claim {claim_id}...")
        dossier = processor.process_claim(claim_id)
        html_content = html_generator.generate_html(dossier)
        
        # Store in memory (works for both local and serverless)
        _in_memory_dossiers[claim_id] = html_content
        
        # Try to save to disk (for local development)
        try:
            os.makedirs(os.path.dirname(html_path), exist_ok=True)
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
        except (OSError, PermissionError):
            # On Vercel/serverless, filesystem is read-only
            # Already stored in memory, so this is fine
            pass
        
        return html_content
    except Exception as e:
        import traceback
        error_msg = str(e)
        traceback.print_exc()
        print(f"[Dossier] Error processing claim {claim_id}: {error_msg}")
        return f"<html><body><h1>Error Processing Claim</h1><p>Error processing claim {claim_id}: {error_msg}</p><p><a href='/'>Back to Dashboard</a></p></body></html>", 500


@app.route('/bed')
def view_bed():
    """View and edit Baseline Expectations Document with user-friendly forms."""
    bed_checker = BEDChecker()
    bed_data = bed_checker.bed
    
    # Build editable requirements HTML
    requirements_html = ""
    for idx, req in enumerate(bed_data.get('requirements', [])):
        req_id = req.get('requirement_id', f'REQ-{idx+1:03d}')
        req_name = req.get('requirement_name', 'N/A')
        is_required = req.get('required', True)
        stage = req.get('stage', '')
        category = req.get('category', 'Existence')
        expected_fields = req.get('expected_fields', [])
        quality_criteria = req.get('quality_criteria', [])
        completeness_threshold = req.get('completeness_threshold', 0.9)
        quality_threshold = req.get('quality_threshold', 0.8)
        
        # Build fields list HTML
        fields_html = ""
        for field in expected_fields:
            fields_html += f'<div class="field-tag"><span>{field}</span><button type="button" class="remove-field" onclick="removeField(\'{req_id}\', \'{field}\')">×</button></div>'
        
        # Build criteria list HTML
        criteria_html = ""
        for crit in quality_criteria:
            criteria_html += f'<div class="criteria-tag"><span>{crit}</span><button type="button" class="remove-criteria" onclick="removeCriteria(\'{req_id}\', \'{crit}\')">×</button></div>'
        
        requirements_html += f"""
                        <div class="requirement-editor" data-req-id="{req_id}">
                            <div class="requirement-header-editable">
                                <div>
                                    <input type="text" class="req-name-input" value="{req_name}" data-req-id="{req_id}" placeholder="Requirement Name">
                                    <span class="req-id-badge">{req_id}</span>
                                </div>
                                <div class="req-controls">
                                    <label class="toggle-switch">
                                        <input type="checkbox" class="req-required-toggle" data-req-id="{req_id}" {'checked' if is_required else ''}>
                                        <span class="toggle-slider"></span>
                                        <span class="toggle-label">{'Required' if is_required else 'Optional'}</span>
                                    </label>
                                    <select class="req-stage-select" data-req-id="{req_id}">
                                        <option value="">Any Stage</option>
                                        <option value="Pre-Adjudication" {'selected' if stage == 'Pre-Adjudication' else ''}>Pre-Adjudication</option>
                                        <option value="Post-Adjudication" {'selected' if stage == 'Post-Adjudication' else ''}>Post-Adjudication</option>
                                    </select>
                                </div>
                            </div>
                            <div class="requirement-body">
                                <div class="form-group">
                                    <label>Category:</label>
                                    <select class="req-category-select" data-req-id="{req_id}">
                                        <option value="Existence" {'selected' if category == 'Existence' else ''}>Existence</option>
                                        <option value="Completeness" {'selected' if category == 'Completeness' else ''}>Completeness</option>
                                        <option value="Quality" {'selected' if category == 'Quality' else ''}>Quality</option>
                                    </select>
                                </div>
                                <div class="form-group">
                                    <label>Expected Fields:</label>
                                    <div class="tags-container" id="fields-{req_id}">
                                        {fields_html}
                                    </div>
                                    <div class="add-item-control">
                                        <input type="text" class="new-field-input" data-req-id="{req_id}" placeholder="Add field name">
                                        <button type="button" class="add-btn" onclick="addField('{req_id}')">Add Field</button>
                                    </div>
                                </div>
                                <div class="form-group">
                                    <label>Quality Criteria:</label>
                                    <div class="tags-container" id="criteria-{req_id}">
                                        {criteria_html}
                                    </div>
                                    <div class="add-item-control">
                                        <input type="text" class="new-criteria-input" data-req-id="{req_id}" placeholder="Add quality criterion">
                                        <button type="button" class="add-btn" onclick="addCriteria('{req_id}')">Add Criterion</button>
                                    </div>
                                </div>
                                <div class="thresholds-group">
                                    <div class="form-group">
                                        <label>Completeness Threshold:</label>
                                        <div class="slider-container">
                                            <input type="range" class="threshold-slider" min="0" max="100" value="{int(completeness_threshold * 100)}" data-req-id="{req_id}" data-type="completeness">
                                            <span class="slider-value">{int(completeness_threshold * 100)}%</span>
                                        </div>
                                    </div>
                                    <div class="form-group">
                                        <label>Quality Threshold:</label>
                                        <div class="slider-container">
                                            <input type="range" class="threshold-slider" min="0" max="100" value="{int(quality_threshold * 100)}" data-req-id="{req_id}" data-type="quality">
                                            <span class="slider-value">{int(quality_threshold * 100)}%</span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
"""
    
    bed_html_template = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>BED Editor | ClaimCenter</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background-color: #f5f5f5;
            }}
            .cc-header {{
                background: linear-gradient(to bottom, #1e3a5f 0%, #2a4a6f 100%);
                color: white;
                padding: 16px 24px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            .cc-header h1 {{
                font-size: 24px;
                font-weight: 600;
            }}
            .cc-content {{
                max-width: 1400px;
                margin: 20px auto;
                padding: 20px;
            }}
            .cc-panel {{
                background: white;
                border: 1px solid #ddd;
                border-radius: 4px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.05);
                margin-bottom: 20px;
            }}
            .cc-panel-header {{
                background: linear-gradient(to bottom, #f8f9fa 0%, #e9ecef 100%);
                padding: 12px 16px;
                border-bottom: 1px solid #ddd;
                font-weight: 600;
                font-size: 14px;
                color: #1e3a5f;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }}
            .cc-panel-body {{
                padding: 16px;
            }}
            .bed-info {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 16px;
                margin-bottom: 20px;
            }}
            .info-item {{
                padding: 12px;
                background: #f8f9fa;
                border-radius: 4px;
                border-left: 3px solid #1e3a5f;
            }}
            .info-label {{
                font-size: 11px;
                color: #666;
                text-transform: uppercase;
                margin-bottom: 4px;
            }}
            .info-value {{
                font-size: 14px;
                font-weight: 600;
                color: #1e3a5f;
            }}
            .bed-editor {{
                width: 100%;
                min-height: 600px;
                font-family: 'Courier New', monospace;
                font-size: 13px;
                padding: 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                background: #f8f9fa;
                white-space: pre;
                overflow-x: auto;
            }}
            textarea.bed-editor {{
                resize: vertical;
            }}
            .cc-button {{
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
                font-weight: 500;
                cursor: pointer;
                text-decoration: none;
                display: inline-block;
                margin-right: 8px;
            }}
            .cc-button-primary {{
                background: #1e3a5f;
                color: white;
            }}
            .cc-button-primary:hover {{
                background: #2a4a6f;
            }}
            .cc-button-secondary {{
                background: #6c757d;
                color: white;
            }}
            .cc-button-secondary:hover {{
                background: #5a6268;
            }}
            .cc-button-success {{
                background: #28a745;
                color: white;
            }}
            .cc-button-success:hover {{
                background: #218838;
            }}
            .action-bar {{
                margin-bottom: 20px;
                padding: 16px;
                background: white;
                border-radius: 4px;
                border: 1px solid #ddd;
            }}
            .requirements-list {{
                margin-top: 20px;
            }}
            .requirement-item {{
                padding: 16px;
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                margin-bottom: 12px;
                background: #f8f9fa;
            }}
            .requirement-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 8px;
            }}
            .requirement-title {{
                font-weight: 600;
                color: #1e3a5f;
                font-size: 14px;
            }}
            .requirement-badge {{
                padding: 4px 10px;
                border-radius: 12px;
                font-size: 11px;
                font-weight: 600;
            }}
            .badge-required {{
                background: #28a745;
                color: white;
            }}
            .badge-optional {{
                background: #6c757d;
                color: white;
            }}
            .requirement-details {{
                font-size: 12px;
                color: #666;
                margin-top: 8px;
            }}
            .requirement-details ul {{
                margin-left: 20px;
                margin-top: 4px;
            }}
            .alert {{
                padding: 12px;
                border-radius: 4px;
                margin-bottom: 16px;
            }}
            .alert-info {{
                background: #d1ecf1;
                border: 1px solid #bee5eb;
                color: #0c5460;
            }}
            .alert-success {{
                background: #d4edda;
                border: 1px solid #c3e6cb;
                color: #155724;
            }}
            .requirement-editor {{
                border: 2px solid #e0e0e0;
                border-radius: 6px;
                margin-bottom: 16px;
                background: white;
                transition: all 0.2s;
            }}
            .requirement-editor:hover {{
                border-color: #1e3a5f;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            }}
            .requirement-header-editable {{
                padding: 16px;
                background: #f8f9fa;
                border-bottom: 1px solid #e0e0e0;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }}
            .req-name-input {{
                font-size: 16px;
                font-weight: 600;
                border: 1px solid #ddd;
                padding: 6px 12px;
                border-radius: 4px;
                width: 300px;
            }}
            .req-id-badge {{
                display: inline-block;
                padding: 4px 10px;
                background: #1e3a5f;
                color: white;
                border-radius: 4px;
                font-size: 11px;
                margin-left: 12px;
                font-weight: 600;
            }}
            .req-controls {{
                display: flex;
                gap: 16px;
                align-items: center;
            }}
            .toggle-switch {{
                position: relative;
                display: inline-flex;
                align-items: center;
                gap: 8px;
                cursor: pointer;
            }}
            .toggle-switch input {{
                display: none;
            }}
            .toggle-slider {{
                width: 44px;
                height: 24px;
                background: #ccc;
                border-radius: 24px;
                position: relative;
                transition: background 0.3s;
            }}
            .toggle-slider::before {{
                content: "";
                position: absolute;
                width: 18px;
                height: 18px;
                border-radius: 50%;
                background: white;
                top: 3px;
                left: 3px;
                transition: transform 0.3s;
            }}
            .toggle-switch input:checked + .toggle-slider {{
                background: #28a745;
            }}
            .toggle-switch input:checked + .toggle-slider::before {{
                transform: translateX(20px);
            }}
            .toggle-label {{
                font-size: 13px;
                font-weight: 500;
                color: #333;
            }}
            .req-stage-select {{
                padding: 6px 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
            }}
            .requirement-body {{
                padding: 16px;
            }}
            .form-group {{
                margin-bottom: 20px;
            }}
            .form-group label {{
                display: block;
                font-weight: 600;
                font-size: 13px;
                color: #1e3a5f;
                margin-bottom: 8px;
            }}
            .req-category-select {{
                padding: 8px 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
                width: 200px;
            }}
            .tags-container {{
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                margin-bottom: 8px;
                min-height: 32px;
                padding: 8px;
                background: #f8f9fa;
                border-radius: 4px;
            }}
            .field-tag, .criteria-tag {{
                display: inline-flex;
                align-items: center;
                gap: 6px;
                padding: 6px 12px;
                background: #1e3a5f;
                color: white;
                border-radius: 16px;
                font-size: 12px;
            }}
            .field-tag span, .criteria-tag span {{
                flex: 1;
            }}
            .remove-field, .remove-criteria {{
                background: rgba(255,255,255,0.3);
                border: none;
                color: white;
                width: 20px;
                height: 20px;
                border-radius: 50%;
                cursor: pointer;
                font-size: 16px;
                line-height: 1;
                padding: 0;
            }}
            .remove-field:hover, .remove-criteria:hover {{
                background: rgba(255,255,255,0.5);
            }}
            .add-item-control {{
                display: flex;
                gap: 8px;
            }}
            .new-field-input, .new-criteria-input {{
                flex: 1;
                padding: 8px 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
            }}
            .add-btn {{
                padding: 8px 16px;
                background: #1e3a5f;
                color: white;
                border: none;
                border-radius: 4px;
                cursor: pointer;
                font-size: 13px;
                font-weight: 500;
            }}
            .add-btn:hover {{
                background: #2a4a6f;
            }}
            .thresholds-group {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
                margin-top: 20px;
                padding-top: 20px;
                border-top: 1px solid #e0e0e0;
            }}
            .slider-container {{
                display: flex;
                align-items: center;
                gap: 12px;
            }}
            .threshold-slider, .weight-slider {{
                flex: 1;
                height: 6px;
                border-radius: 3px;
                background: #e0e0e0;
                outline: none;
            }}
            .threshold-slider::-webkit-slider-thumb, .weight-slider::-webkit-slider-thumb {{
                appearance: none;
                width: 18px;
                height: 18px;
                border-radius: 50%;
                background: #1e3a5f;
                cursor: pointer;
            }}
            .slider-value {{
                min-width: 50px;
                font-weight: 600;
                color: #1e3a5f;
                text-align: right;
            }}
            .weights-editor {{
                max-width: 600px;
            }}
            .weight-control {{
                margin-bottom: 20px;
            }}
            .weight-control label {{
                display: block;
                font-weight: 600;
                margin-bottom: 8px;
                color: #1e3a5f;
            }}
            .weight-summary {{
                margin-top: 20px;
                padding-top: 20px;
                border-top: 2px solid #1e3a5f;
                font-size: 14px;
            }}
            .thresholds-editor {{
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 20px;
            }}
            .threshold-control {{
                display: flex;
                flex-direction: column;
                gap: 8px;
            }}
            .threshold-control label {{
                font-weight: 600;
                color: #1e3a5f;
                font-size: 13px;
            }}
            .threshold-input {{
                padding: 10px;
                border: 2px solid #ddd;
                border-radius: 4px;
                font-size: 16px;
                font-weight: 600;
                width: 100px;
            }}
            .threshold-input:focus {{
                border-color: #1e3a5f;
                outline: none;
            }}
        </style>
    </head>
    <body>
        <div class="cc-header">
            <h1>📋 Baseline Expectations Document (BED) Editor</h1>
            <p style="margin-top: 8px; opacity: 0.9; font-size: 14px;">Configure requirements and scoring criteria</p>
        </div>
        <div class="cc-content">
            <div class="action-bar">
                <a href="/" class="cc-button cc-button-secondary">← Back to Dashboard</a>
                <button onclick="saveBED()" class="cc-button cc-button-success" id="saveBtn">Save All Changes</button>
                <button onclick="toggleYamlPanel()" class="cc-button cc-button-secondary" id="yamlBtn">Show YAML (Advanced)</button>
            </div>
            
            <div class="alert alert-info">
                <strong>Note:</strong> Changes to the BED will immediately affect how claims are scored and analyzed. 
                The system reloads the BED on each claim processing, so changes take effect immediately.
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">
                    <span>BED Information</span>
                </div>
                <div class="cc-panel-body">
                    <div class="bed-info">
                        <div class="info-item">
                            <div class="info-label">Version</div>
                            <div class="info-value">{{ version }}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">Effective Date</div>
                            <div class="info-value">{{ effective_date }}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">Claim Type</div>
                            <div class="info-value">{{ claim_type }}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">Stage</div>
                            <div class="info-value">{{ stage }}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">Total Requirements</div>
                            <div class="info-value">{{ total_requirements }}</div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">
                    <span>Requirements Overview</span>
                </div>
                <div class="cc-panel-body">
                    <div class="requirements-list">
{requirements_html}
                    </div>
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">
                    <span>Edit Requirements</span>
                    <span style="font-size: 12px; font-weight: normal; opacity: 0.7;">Click on any requirement to expand and edit</span>
                </div>
                <div class="cc-panel-body">
                    <div class="requirements-editor">
{requirements_html}
                    </div>
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">Scoring Weights</div>
                <div class="cc-panel-body">
                    <div class="weights-editor">
                        <div class="weight-control">
                            <label>Existence Weight:</label>
                            <div class="slider-container">
                                <input type="range" class="weight-slider" min="0" max="100" value="{existence_weight}" data-weight="existence">
                                <span class="slider-value">{existence_weight}%</span>
                            </div>
                        </div>
                        <div class="weight-control">
                            <label>Completeness Weight:</label>
                            <div class="slider-container">
                                <input type="range" class="weight-slider" min="0" max="100" value="{completeness_weight}" data-weight="completeness">
                                <span class="slider-value">{completeness_weight}%</span>
                            </div>
                        </div>
                        <div class="weight-control">
                            <label>Quality Weight:</label>
                            <div class="slider-container">
                                <input type="range" class="weight-slider" min="0" max="100" value="{quality_weight}" data-weight="quality">
                                <span class="slider-value">{quality_weight}%</span>
                            </div>
                        </div>
                        <div class="weight-summary">
                            <strong>Total: <span id="weight-total">100</span>%</strong>
                            <span id="weight-warning" style="color: #dc3545; margin-left: 10px; display: none;">Weights must total 100%</span>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">Readiness Thresholds</div>
                <div class="cc-panel-body">
                    <div class="thresholds-editor">
                        <div class="threshold-control">
                            <label>High Threshold:</label>
                            <input type="number" class="threshold-input" min="0" max="100" value="{high_threshold}" data-threshold="high">
                            <span>points</span>
                        </div>
                        <div class="threshold-control">
                            <label>Medium Threshold:</label>
                            <input type="number" class="threshold-input" min="0" max="100" value="{medium_threshold}" data-threshold="medium">
                            <span>points</span>
                        </div>
                        <div class="threshold-control">
                            <label>Low Threshold:</label>
                            <input type="number" class="threshold-input" min="0" max="100" value="{low_threshold}" data-threshold="low">
                            <span>points</span>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="cc-panel" style="display: none;" id="yaml-panel">
                <div class="cc-panel-header">
                    <span>YAML Source (Advanced)</span>
                    <button onclick="toggleYamlPanel()" class="cc-button cc-button-secondary" style="font-size: 11px;">Hide</button>
                </div>
                <div class="cc-panel-body">
                    <textarea id="bedYaml" class="bed-editor" readonly>{bed_yaml}</textarea>
                </div>
            </div>
        </div>
        
        <script>
            // Update slider values as user moves them
            document.querySelectorAll('.threshold-slider, .weight-slider').forEach(slider => {{
                slider.addEventListener('input', function() {{
                    const valueSpan = this.parentElement.querySelector('.slider-value');
                    valueSpan.textContent = this.value + '%';
                    
                    // Update weight total
                    if (this.classList.contains('weight-slider')) {{
                        updateWeightTotal();
                    }}
                }});
            }});
            
            // Update weight total
            function updateWeightTotal() {{
                const weights = Array.from(document.querySelectorAll('.weight-slider')).map(s => parseInt(s.value));
                const total = weights.reduce((a, b) => a + b, 0);
                document.getElementById('weight-total').textContent = total;
                
                const warning = document.getElementById('weight-warning');
                if (total !== 100) {{
                    warning.style.display = 'inline';
                    warning.textContent = `Weights total ${{total}}% (must be 100%)`;
                }} else {{
                    warning.style.display = 'none';
                }}
            }}
            
            // Add field to requirement
            function addField(reqId) {{
                const input = document.querySelector(`.new-field-input[data-req-id="${{reqId}}"]`);
                const fieldName = input.value.trim();
                if (!fieldName) return;
                
                const container = document.getElementById(`fields-${{reqId}}`);
                const fieldTag = document.createElement('div');
                fieldTag.className = 'field-tag';
                fieldTag.innerHTML = `<span>${{fieldName}}</span><button type="button" class="remove-field" onclick="this.parentElement.remove()">×</button>`;
                container.appendChild(fieldTag);
                input.value = '';
            }}
            
            // Add criteria to requirement
            function addCriteria(reqId) {{
                const input = document.querySelector(`.new-criteria-input[data-req-id="${{reqId}}"]`);
                const criteriaText = input.value.trim();
                if (!criteriaText) return;
                
                const container = document.getElementById(`criteria-${{reqId}}`);
                const criteriaTag = document.createElement('div');
                criteriaTag.className = 'criteria-tag';
                criteriaTag.innerHTML = `<span>${{criteriaText}}</span><button type="button" class="remove-criteria" onclick="this.parentElement.remove()">×</button>`;
                container.appendChild(criteriaTag);
                input.value = '';
            }}
            
            // Remove field
            function removeField(reqId, fieldName) {{
                // Handled by inline onclick
            }}
            
            // Remove criteria
            function removeCriteria(reqId, criteriaText) {{
                // Handled by inline onclick
            }}
            
            // Update toggle label
            document.querySelectorAll('.req-required-toggle').forEach(toggle => {{
                toggle.addEventListener('change', function() {{
                    const label = this.parentElement.querySelector('.toggle-label');
                    label.textContent = this.checked ? 'Required' : 'Optional';
                }});
            }});
            
            // Allow Enter key to add fields/criteria
            document.querySelectorAll('.new-field-input, .new-criteria-input').forEach(input => {{
                input.addEventListener('keypress', function(e) {{
                    if (e.key === 'Enter') {{
                        e.preventDefault();
                        const reqId = this.getAttribute('data-req-id');
                        if (this.classList.contains('new-field-input')) {{
                            addField(reqId);
                        }} else {{
                            addCriteria(reqId);
                        }}
                    }}
                }});
            }});
            
            // Toggle YAML panel
            function toggleYamlPanel() {{
                const panel = document.getElementById('yaml-panel');
                const btn = document.getElementById('yamlBtn');
                if (panel.style.display === 'none') {{
                    panel.style.display = 'block';
                    btn.textContent = 'Hide YAML';
                }} else {{
                    panel.style.display = 'none';
                    btn.textContent = 'Show YAML (Advanced)';
                }}
            }}
            
            // Save BED from form data
            function saveBED() {{
                // Collect all requirement data
                const requirements = [];
                document.querySelectorAll('.requirement-editor').forEach(editor => {{
                    const reqId = editor.getAttribute('data-req-id');
                    const reqName = editor.querySelector('.req-name-input').value;
                    const required = editor.querySelector('.req-required-toggle').checked;
                    const stage = editor.querySelector('.req-stage-select').value;
                    const category = editor.querySelector('.req-category-select').value;
                    
                    // Collect fields
                    const fields = Array.from(editor.querySelectorAll('.field-tag span')).map(s => s.textContent.trim());
                    
                    // Collect criteria
                    const criteria = Array.from(editor.querySelectorAll('.criteria-tag span')).map(s => s.textContent.trim());
                    
                    // Get thresholds
                    const completenessSlider = editor.querySelector('.threshold-slider[data-type="completeness"]');
                    const qualitySlider = editor.querySelector('.threshold-slider[data-type="quality"]');
                    const completenessThreshold = parseInt(completenessSlider.value) / 100;
                    const qualityThreshold = parseInt(qualitySlider.value) / 100;
                    
                    requirements.push({{
                        requirement_id: reqId,
                        requirement_name: reqName,
                        category: category,
                        required: required,
                        stage: stage || null,
                        expected_fields: fields,
                        quality_criteria: criteria,
                        completeness_threshold: completenessThreshold,
                        quality_threshold: qualityThreshold
                    }});
                }});
                
                // Collect scoring weights
                const existenceWeight = parseInt(document.querySelector('.weight-slider[data-weight="existence"]').value) / 100;
                const completenessWeight = parseInt(document.querySelector('.weight-slider[data-weight="completeness"]').value) / 100;
                const qualityWeight = parseInt(document.querySelector('.weight-slider[data-weight="quality"]').value) / 100;
                
                // Collect thresholds
                const highThreshold = parseInt(document.querySelector('.threshold-input[data-threshold="high"]').value);
                const mediumThreshold = parseInt(document.querySelector('.threshold-input[data-threshold="medium"]').value);
                const lowThreshold = parseInt(document.querySelector('.threshold-input[data-threshold="low"]').value);
                
                // Validate weights total 100%
                if (Math.abs(existenceWeight + completenessWeight + qualityWeight - 1.0) > 0.01) {{
                    alert('Scoring weights must total 100%. Current total: ' + Math.round((existenceWeight + completenessWeight + qualityWeight) * 100) + '%');
                    return;
                }}
                
                // Build BED structure
                const bedData = {{
                    version: "1.0",
                    effective_date: new Date().toISOString().split('T')[0],
                    claim_type: "Motor",
                    stage: "Pre-Adjudication",
                    requirements: requirements,
                    scoring_weights: {{
                        existence: existenceWeight,
                        completeness: completenessWeight,
                        quality: qualityWeight
                    }},
                    readiness_thresholds: {{
                        high: highThreshold,
                        medium: mediumThreshold,
                        low: lowThreshold
                    }}
                }};
                
                // Convert to YAML and save
                fetch('/api/bed/save-form', {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json',
                    }},
                    body: JSON.stringify({{ bed_data: bedData }})
                }})
                .then(response => response.json())
                .then(data => {{
                    if (data.status === 'success') {{
                        alert('BED saved successfully! Changes will take effect on next claim processing.');
                        location.reload();
                    }} else {{
                        alert('Error saving BED: ' + data.message);
                    }}
                }})
                .catch(error => {{
                    alert('Error: ' + error.message);
                }});
            }}
            
            // Initialize weight total display
            updateWeightTotal();
        </script>
    </body>
    </html>
    """
    
    scoring_weights = bed_data.get('scoring_weights', {})
    readiness_thresholds = bed_data.get('readiness_thresholds', {})
    
    # Generate YAML for advanced editor (if needed)
    bed_yaml = yaml.dump(bed_data, default_flow_style=False, sort_keys=False, allow_unicode=True)
    
    # Escape YAML for HTML (escape quotes and special chars)
    import html
    bed_yaml_escaped = html.escape(bed_yaml)
    
    # Build the final HTML by replacing placeholders
    html_content = bed_html_template.format(
        version=bed_data.get('version', 'N/A'),
        effective_date=bed_data.get('effective_date', 'N/A'),
        claim_type=bed_data.get('claim_type', 'N/A'),
        stage=bed_data.get('stage', 'N/A'),
        total_requirements=len(bed_data.get('requirements', [])),
        requirements_html=requirements_html,
        bed_yaml=bed_yaml_escaped,
        existence_weight=int(scoring_weights.get('existence', 0) * 100),
        completeness_weight=int(scoring_weights.get('completeness', 0) * 100),
        quality_weight=int(scoring_weights.get('quality', 0) * 100),
        high_threshold=readiness_thresholds.get('high', 0),
        medium_threshold=readiness_thresholds.get('medium', 0),
        low_threshold=readiness_thresholds.get('low', 0)
    )
    
    return html_content


@app.route('/api/bed')
def api_get_bed():
    """API endpoint to get BED data."""
    bed_checker = BEDChecker()
    return jsonify(bed_checker.bed)


@app.route('/api/bed/save', methods=['POST'])
def api_save_bed():
    """API endpoint to save BED data from YAML."""
    try:
        data = request.get_json()
        yaml_content = data.get('yaml_content', '')
        
        # Validate YAML
        try:
            bed_data = yaml.safe_load(yaml_content)
            if not bed_data or 'requirements' not in bed_data:
                return jsonify({
                    "status": "error",
                    "message": "Invalid BED format: missing requirements"
                }), 400
        except yaml.YAMLError as e:
            return jsonify({
                "status": "error",
                "message": f"Invalid YAML: {str(e)}"
            }), 400
        
        # Save to file (handle read-only filesystem gracefully)
        bed_path = processor.config["bed"]["path"]
        try:
            with open(bed_path, 'w', encoding='utf-8') as f:
                f.write(yaml_content)
            # Reload BED checker
            processor.bed_checker.reload_bed()
            return jsonify({
                "status": "success",
                "message": "BED saved successfully"
            })
        except (OSError, PermissionError):
            # On Vercel/serverless, filesystem may be read-only
            # BED changes won't persist, but we can still reload from existing file
            processor.bed_checker.reload_bed()
            return jsonify({
                "status": "warning",
                "message": "BED updated in memory but could not save to disk (read-only filesystem)"
            })
    
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/bed/save-form', methods=['POST'])
def api_save_bed_form():
    """API endpoint to save BED data from form (user-friendly)."""
    try:
        data = request.get_json()
        bed_data = data.get('bed_data', {})
        
        # Validate structure
        if not bed_data or 'requirements' not in bed_data:
            return jsonify({
                "status": "error",
                "message": "Invalid BED format: missing requirements"
            }), 400
        
        # Validate scoring weights total 100%
        weights = bed_data.get('scoring_weights', {})
        total_weight = weights.get('existence', 0) + weights.get('completeness', 0) + weights.get('quality', 0)
        if abs(total_weight - 1.0) > 0.01:
            return jsonify({
                "status": "error",
                "message": f"Scoring weights must total 100%. Current total: {int(total_weight * 100)}%"
            }), 400
        
        # Convert to YAML
        yaml_content = yaml.dump(bed_data, default_flow_style=False, sort_keys=False, allow_unicode=True)
        
        # Save to file (handle read-only filesystem gracefully)
        bed_path = processor.config["bed"]["path"]
        try:
            with open(bed_path, 'w', encoding='utf-8') as f:
                f.write(yaml_content)
            # Reload BED checker
            processor.bed_checker.reload_bed()
            return jsonify({
                "status": "success",
                "message": "BED saved successfully"
            })
        except (OSError, PermissionError):
            # On Vercel/serverless, filesystem may be read-only
            # BED changes won't persist, but we can still reload from existing file
            processor.bed_checker.reload_bed()
            return jsonify({
                "status": "warning",
                "message": "BED updated in memory but could not save to disk (read-only filesystem)"
            })
    
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/claims')
def api_claims():
    """API endpoint to list all claims."""
    claims = []
    
    # Check in-memory storage first
    for claim_id, claim_data in _in_memory_claims.items():
        claims.append({
            "claim_id": claim_data["claim_id"],
            "incident_date": claim_data.get("incident_date"),
            "document_count": len(claim_data.get("documents", []))
        })
    
    # Also check file system (for local development)
    try:
        claim_files = glob.glob("data/synthetic/CLM-*.json")
        for claim_file in claim_files:
            claim_id_from_file = os.path.basename(claim_file).replace('.json', '')
            # Skip if already in memory
            if claim_id_from_file in _in_memory_claims:
                continue
            
            try:
                with open(claim_file, 'r') as f:
                    claim_data = json.load(f)
                    claims.append({
                        "claim_id": claim_data["claim_id"],
                        "incident_date": claim_data.get("incident_date"),
                        "document_count": len(claim_data.get("documents", []))
                    })
            except (OSError, PermissionError, json.JSONDecodeError):
                continue
    except (OSError, PermissionError):
        pass
    
    return jsonify(claims)


if __name__ == '__main__':
    print("=" * 80)
    print("LiabilityIQ Web Application - ClaimCenter Style Interface")
    print("=" * 80)
    print("\nStarting web server...")
    print("Open your browser to: http://localhost:5000")
    print("\nPress Ctrl+C to stop the server.")
    print("=" * 80)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
