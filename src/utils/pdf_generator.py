"""
Professional PDF generator for creating official-looking insurance documents.
"""
import os
import re
from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, black, white, grey
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, KeepTogether
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas


class PDFGenerator:
    """Generates professional PDF files from document content."""
    
    def __init__(self, output_dir: str = "data/documents"):
        """
        Initialize PDF generator.
        
        Args:
            output_dir: Directory to save PDF files
        """
        self.output_dir = output_dir
        # Try to create directory, but handle read-only filesystems (e.g., Vercel)
        try:
            os.makedirs(output_dir, exist_ok=True)
        except (OSError, PermissionError):
            # On serverless platforms, filesystem may be read-only
            # PDFs will be generated in memory and returned directly
            pass
        self.company_name = "Insurance Company Ltd"
        self.company_color = HexColor('#1e3a5f')
    
    def _add_header_footer(self, canvas_obj, doc, document_type: str, claim_id: str):
        """Add professional header and footer to each page - document-specific styling."""
        canvas_obj.saveState()
        
        # Completely different header styles for each document type
        if "Police" in document_type or "POLICE" in document_type.upper():
            # Police reports: Dark blue government header with official seal style
            canvas_obj.setFillColor(HexColor('#003366'))  # Deep navy blue
            canvas_obj.rect(0, letter[1] - 0.75*inch, letter[0], 0.75*inch, fill=1)
            # Add subtle border
            canvas_obj.setStrokeColor(HexColor('#001a33'))
            canvas_obj.setLineWidth(2)
            canvas_obj.rect(0, letter[1] - 0.75*inch, letter[0], 0.75*inch, fill=0, stroke=1)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont("Helvetica-Bold", 16)
            canvas_obj.drawCentredString(letter[0]/2, letter[1] - 0.28*inch, "AUSTRALIAN POLICE FORCE")
            canvas_obj.setFont("Helvetica", 10)
            canvas_obj.drawCentredString(letter[0]/2, letter[1] - 0.48*inch, "OFFICIAL INCIDENT REPORT")
            # Footer for police reports
            canvas_obj.setFillColor(HexColor('#003366'))
            canvas_obj.setFont("Helvetica-Bold", 8)
            canvas_obj.drawCentredString(letter[0]/2, 0.3*inch, f"Page {canvas_obj.getPageNumber()} | CONFIDENTIAL - LAW ENFORCEMENT USE ONLY")
            canvas_obj.setFont("Helvetica", 7)
            canvas_obj.drawCentredString(letter[0]/2, 0.15*inch, f"Report Date: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        elif "FNOL" in document_type.upper():
            # FNOL: Insurance company branded header (bright blue)
            canvas_obj.setFillColor(HexColor('#0066cc'))  # Bright insurance blue
            canvas_obj.rect(0, letter[1] - 0.85*inch, letter[0], 0.85*inch, fill=1)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont("Helvetica-Bold", 18)
            canvas_obj.drawString(0.5*inch, letter[1] - 0.35*inch, "FIRST NOTICE OF LOSS")
            canvas_obj.setFont("Helvetica", 11)
            canvas_obj.drawString(0.5*inch, letter[1] - 0.55*inch, "Motor Vehicle Claim Form")
            canvas_obj.setFont("Helvetica-Bold", 10)
            canvas_obj.drawRightString(letter[0] - 0.5*inch, letter[1] - 0.35*inch, f"Claim: {claim_id}")
            # Standard footer
            canvas_obj.setFillColor(grey)
            canvas_obj.setFont("Helvetica", 8)
            canvas_obj.drawCentredString(letter[0]/2, 0.3*inch, f"Page {canvas_obj.getPageNumber()} | Confidential - For Internal Use Only")
            canvas_obj.drawCentredString(letter[0]/2, 0.15*inch, f"Generated: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        elif "Third Party" in document_type or "THIRD PARTY" in document_type.upper():
            # Third party statements: Different color (teal/green) to distinguish from claimant
            canvas_obj.setFillColor(HexColor('#00695c'))  # Teal green
            canvas_obj.rect(0, letter[1] - 0.7*inch, letter[0], 0.7*inch, fill=1)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont("Helvetica-Bold", 17)
            canvas_obj.drawCentredString(letter[0]/2, letter[1] - 0.3*inch, "THIRD PARTY STATEMENT")
            canvas_obj.setFont("Helvetica", 10)
            canvas_obj.drawCentredString(letter[0]/2, letter[1] - 0.5*inch, "Witness Statement - Motor Vehicle Incident")
            canvas_obj.setFont("Helvetica-Bold", 9)
            canvas_obj.drawRightString(letter[0] - 0.5*inch, letter[1] - 0.3*inch, f"Claim: {claim_id}")
            # Standard footer
            canvas_obj.setFillColor(grey)
            canvas_obj.setFont("Helvetica", 8)
            canvas_obj.drawCentredString(letter[0]/2, 0.3*inch, f"Page {canvas_obj.getPageNumber()} | Confidential - For Internal Use Only")
            canvas_obj.drawCentredString(letter[0]/2, 0.15*inch, f"Generated: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        elif "Statement" in document_type and "Third" not in document_type:
            # Claimant statements: Purple/maroon for legal document feel
            canvas_obj.setFillColor(HexColor('#6a1b9a'))  # Deep purple
            canvas_obj.rect(0, letter[1] - 0.75*inch, letter[0], 0.75*inch, fill=1)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont("Helvetica-Bold", 18)
            canvas_obj.drawCentredString(letter[0]/2, letter[1] - 0.3*inch, "CLAIMANT STATEMENT")
            canvas_obj.setFont("Helvetica", 10)
            canvas_obj.drawCentredString(letter[0]/2, letter[1] - 0.5*inch, "Formal Statement of Events - Under Oath")
            canvas_obj.setFont("Helvetica-Bold", 9)
            canvas_obj.drawRightString(letter[0] - 0.5*inch, letter[1] - 0.3*inch, f"Claim: {claim_id}")
            # Standard footer
            canvas_obj.setFillColor(grey)
            canvas_obj.setFont("Helvetica", 8)
            canvas_obj.drawCentredString(letter[0]/2, 0.3*inch, f"Page {canvas_obj.getPageNumber()} | Confidential - For Internal Use Only")
            canvas_obj.drawCentredString(letter[0]/2, 0.15*inch, f"Generated: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        elif "Email" in document_type.upper() or "CORRESPONDENCE" in document_type.upper():
            # Email/Correspondence: Light gray header like email client
            canvas_obj.setFillColor(HexColor('#e0e0e0'))  # Light gray
            canvas_obj.rect(0, letter[1] - 0.65*inch, letter[0], 0.65*inch, fill=1)
            canvas_obj.setStrokeColor(HexColor('#bdbdbd'))
            canvas_obj.setLineWidth(1)
            canvas_obj.rect(0, letter[1] - 0.65*inch, letter[0], 0.65*inch, fill=0, stroke=1)
            canvas_obj.setFillColor(HexColor('#424242'))
            canvas_obj.setFont("Helvetica-Bold", 14)
            canvas_obj.drawString(0.5*inch, letter[1] - 0.3*inch, "EMAIL CORRESPONDENCE")
            canvas_obj.setFont("Helvetica", 9)
            canvas_obj.drawRightString(letter[0] - 0.5*inch, letter[1] - 0.3*inch, f"Claim: {claim_id}")
            # Minimal footer
            canvas_obj.setFillColor(HexColor('#9e9e9e'))
            canvas_obj.setFont("Helvetica", 7)
            canvas_obj.drawCentredString(letter[0]/2, 0.2*inch, f"Page {canvas_obj.getPageNumber()}")
        elif "Call" in document_type.upper() or "TRANSCRIPT" in document_type.upper():
            # Call transcripts: Orange header like phone/communication
            canvas_obj.setFillColor(HexColor('#ff6f00'))  # Orange
            canvas_obj.rect(0, letter[1] - 0.7*inch, letter[0], 0.7*inch, fill=1)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont("Helvetica-Bold", 16)
            canvas_obj.drawCentredString(letter[0]/2, letter[1] - 0.3*inch, "CALL TRANSCRIPT")
            canvas_obj.setFont("Helvetica", 10)
            canvas_obj.drawCentredString(letter[0]/2, letter[1] - 0.5*inch, "Telephone Conversation Record")
            canvas_obj.setFont("Helvetica-Bold", 9)
            canvas_obj.drawRightString(letter[0] - 0.5*inch, letter[1] - 0.3*inch, f"Claim: {claim_id}")
            # Standard footer
            canvas_obj.setFillColor(grey)
            canvas_obj.setFont("Helvetica", 8)
            canvas_obj.drawCentredString(letter[0]/2, 0.3*inch, f"Page {canvas_obj.getPageNumber()} | Confidential - For Internal Use Only")
            canvas_obj.drawCentredString(letter[0]/2, 0.15*inch, f"Generated: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        elif "Repair" in document_type or "QUOTE" in document_type.upper():
            # Repair quotes: Dark gray business header
            canvas_obj.setFillColor(HexColor('#37474f'))  # Dark gray-blue
            canvas_obj.rect(0, letter[1] - 0.75*inch, letter[0], 0.75*inch, fill=1)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont("Helvetica-Bold", 18)
            canvas_obj.drawString(0.5*inch, letter[1] - 0.35*inch, "REPAIR QUOTE")
            canvas_obj.setFont("Helvetica", 10)
            canvas_obj.drawString(0.5*inch, letter[1] - 0.55*inch, "Vehicle Damage Assessment & Pricing")
            canvas_obj.setFont("Helvetica-Bold", 9)
            canvas_obj.drawRightString(letter[0] - 0.5*inch, letter[1] - 0.35*inch, f"Quote Ref: {claim_id}")
            # Business footer
            canvas_obj.setFillColor(HexColor('#546e7a'))
            canvas_obj.setFont("Helvetica", 8)
            canvas_obj.drawCentredString(letter[0]/2, 0.3*inch, f"Page {canvas_obj.getPageNumber()} | Valid Until Date Shown")
            canvas_obj.drawCentredString(letter[0]/2, 0.15*inch, f"Generated: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        else:
            # Generic insurance documents: Standard blue
            canvas_obj.setFillColor(self.company_color)
            canvas_obj.rect(0, letter[1] - 0.8*inch, letter[0], 0.8*inch, fill=1)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont("Helvetica-Bold", 16)
            canvas_obj.drawString(0.5*inch, letter[1] - 0.35*inch, self.company_name)
            canvas_obj.setFont("Helvetica", 10)
            canvas_obj.drawString(0.5*inch, letter[1] - 0.55*inch, document_type.upper())
            canvas_obj.setFont("Helvetica-Bold", 9)
            canvas_obj.drawRightString(letter[0] - 0.5*inch, letter[1] - 0.35*inch, f"Claim: {claim_id}")
            # Standard footer
            canvas_obj.setFillColor(grey)
            canvas_obj.setFont("Helvetica", 8)
            canvas_obj.drawCentredString(letter[0]/2, 0.3*inch, f"Page {canvas_obj.getPageNumber()} | Confidential - For Internal Use Only")
            canvas_obj.drawCentredString(letter[0]/2, 0.15*inch, f"Generated: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        
        canvas_obj.restoreState()
    
    def create_pdf(self, document_id: str, title: str, content: str, 
                   document_type: str, claim_id: str, created_date: datetime,
                   metadata: dict = None) -> str:
        """
        Create a professional PDF file from document content.
        
        Args:
            document_id: Document ID
            title: Document title
            content: Document text content
            document_type: Type of document
            claim_id: Claim ID
            created_date: Creation date
            metadata: Additional metadata
        
        Returns:
            Path to created PDF file
        """
        # Create claim-specific directory
        claim_dir = os.path.join(self.output_dir, claim_id)
        try:
            os.makedirs(claim_dir, exist_ok=True)
        except (OSError, PermissionError):
            pass  # Read-only filesystem on serverless platforms
        
        # Generate PDF filename
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_title = safe_title[:50]
        pdf_filename = f"{document_id}_{safe_title}.pdf"
        pdf_path = os.path.join(claim_dir, pdf_filename) if claim_dir else None
        
        # Use BytesIO for in-memory PDF generation (works on read-only filesystems)
        pdf_buffer = BytesIO()
        
        # Create PDF with custom header/footer
        doc = SimpleDocTemplate(
            pdf_buffer,  # Use BytesIO instead of file path
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=1.0*inch,
            bottomMargin=0.6*inch
        )
        
        # Build story based on document type
        story = []
        
        # Route to specific PDF creators based on document type
        if document_type == "FNOL" or "FNOL" in document_type.upper():
            story = self._create_fnol_pdf(content, claim_id, document_id, created_date, metadata)
        elif "Third Party" in document_type or "THIRD PARTY" in document_type.upper():
            story = self._create_third_party_statement_pdf(content, claim_id, document_id, created_date, metadata)
        elif "Statement" in document_type and "Third" not in document_type:
            story = self._create_statement_pdf(content, claim_id, document_id, created_date, metadata)
        elif "Police" in document_type or "POLICE" in document_type.upper():
            story = self._create_police_report_pdf(content, claim_id, document_id, created_date, metadata)
        elif "Repair" in document_type or "QUOTE" in document_type.upper():
            story = self._create_repair_quote_pdf(content, claim_id, document_id, created_date, metadata)
        elif "Email" in document_type.upper() or "CORRESPONDENCE" in document_type.upper():
            story = self._create_correspondence_pdf(content, claim_id, document_id, created_date, metadata)
        elif "Call" in document_type.upper() or "TRANSCRIPT" in document_type.upper():
            story = self._create_call_transcript_pdf(content, claim_id, document_id, created_date, metadata)
        else:
            story = self._create_generic_pdf(content, document_type, claim_id, document_id, created_date, metadata)
        
        # Build PDF with header/footer
        doc.build(story, onFirstPage=lambda c, d: self._add_header_footer(c, d, document_type, claim_id),
                  onLaterPages=lambda c, d: self._add_header_footer(c, d, document_type, claim_id))
        
        # Get PDF bytes
        pdf_bytes = pdf_buffer.getvalue()
        pdf_buffer.close()
        
        # Try to save to disk (for local development)
        if pdf_path:
            try:
                with open(pdf_path, 'wb') as f:
                    f.write(pdf_bytes)
            except (OSError, PermissionError):
                # On serverless, filesystem is read-only - that's okay
                pass
        
        # Store PDF bytes in memory (accessible via get_pdf_bytes method)
        if not hasattr(self, '_pdf_cache'):
            self._pdf_cache = {}
        self._pdf_cache[f"{claim_id}:{document_id}"] = pdf_bytes
        
        return pdf_path if pdf_path and os.path.exists(pdf_path) else f"memory:{claim_id}:{document_id}"
    
    def _create_fnol_pdf(self, content: str, claim_id: str, doc_id: str, 
                         created_date: datetime, metadata: dict) -> list:
        """Create professional Australian FNOL form PDF."""
        story = []
        styles = getSampleStyleSheet()
        data = self._parse_content(content)
        
        # Extract insurance company name
        insurance_company = "Insurance Company"
        for line in content.split('\n'):
            if any(comp in line for comp in ['AAMI', 'NRMA', 'RACV', 'RACQ', 'RAA', 'Allianz', 'Suncorp', 'Youi', 'QBE', 'CGU', 'GIO']):
                insurance_company = line.strip()
                break
        
        # Title with bright blue insurance branding (matching header)
        title_style = ParagraphStyle(
            'FNOLTitle',
            parent=styles['Heading1'],
            fontSize=22,
            textColor=HexColor('#0066cc'),  # Bright insurance blue
            spaceAfter=8,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        story.append(Paragraph("FIRST NOTICE OF LOSS", title_style))
        story.append(Paragraph(insurance_company, ParagraphStyle(
            'Company', parent=styles['Normal'], fontSize=15, alignment=TA_CENTER, 
            textColor=HexColor('#0066cc'), spaceAfter=5, fontName='Helvetica-Bold'
        )))
        story.append(Paragraph("Motor Vehicle Claim Form", ParagraphStyle(
            'Subtitle', parent=styles['Normal'], fontSize=11, alignment=TA_CENTER, 
            spaceAfter=25, textColor=grey
        )))
        
        # Extract data from content
        data = self._parse_content(content)
        
        # Form sections with tables - Australian format
        sections = [
            ("CLAIM INFORMATION", [
                ("Claim Number:", claim_id),
                ("Date of Loss:", data.get("Date of Loss", "N/A")),
                ("Date Reported:", data.get("Date Reported", "N/A")),
                ("Delay:", data.get("Delay", "N/A")),
            ]),
            ("POLICYHOLDER INFORMATION", [
                ("Name:", data.get("Name", "N/A")),
                ("Policy Number:", data.get("Policy Number", "N/A")),
                ("Date of Birth:", data.get("Date of Birth", "N/A")),
                ("Contact:", data.get("Contact", "N/A")),
                ("Email:", data.get("Email", "N/A")),
                ("Address:", data.get("Address", "N/A")),
            ]),
            ("VEHICLE INFORMATION", [
                ("Make/Model:", data.get("Make/Model", "N/A")),
                ("Registration:", data.get("Registration", "N/A")),
                ("Year:", data.get("Year", "N/A")),
                ("VIN:", data.get("VIN", "N/A")),
            ]),
            ("INCIDENT DETAILS", [
                ("Location:", data.get("Location", "N/A")),
                ("Type:", data.get("Type", "N/A")),
                ("Description:", data.get("Description", "N/A")[:300] + "..." if len(data.get("Description", "")) > 300 else data.get("Description", "N/A")),
            ]),
            ("THIRD PARTY INFORMATION", [
                ("Name:", data.get("Name", "N/A")),
                ("Registration:", data.get("Registration", "N/A")),
                ("Contact:", data.get("Contact", "N/A")),
            ]),
        ]
        
        for section_title, fields in sections:
            story.append(Spacer(1, 0.25*inch))
            fnol_section_style = ParagraphStyle(
                'FNOLSection',
                parent=styles['Heading2'],
                fontSize=12,
                textColor=HexColor('#0066cc'),  # Bright blue matching header
                spaceAfter=8,
                spaceBefore=5,
                fontName='Helvetica-Bold',
                borderWidth=2,
                borderColor=HexColor('#0066cc'),
                borderPadding=6
            )
            story.append(Paragraph(f"<b>{section_title}</b>", fnol_section_style))
            story.append(self._create_field_table(fields))
        
        # Signature section - Australian format
        story.append(Spacer(1, 0.4*inch))
        sig_data = [
            ["", ""],
            ["Signature:", "_________________________"],
            ["Print Name:", data.get("Name", "N/A")],
            ["Date:", created_date.strftime("%d/%m/%Y")],
            ["", ""],
            ["<i>I declare that the information provided is true and correct to the best of my knowledge.</i>", ""],
        ]
        sig_table = Table(sig_data, colWidths=[2*inch, 4*inch])
        sig_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, 3), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, 3), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('TOPPADDING', (1, 1), (1, 1), 20),
            ('ITALIC', (0, 5), (0, 5), True),
            ('GRID', (0, 0), (-1, 3), 0.5, grey),
        ]))
        story.append(sig_table)
        
        return story
    
    def _create_statement_pdf(self, content: str, claim_id: str, doc_id: str,
                              created_date: datetime, metadata: dict) -> list:
        """Create professional Australian statement PDF."""
        story = []
        styles = getSampleStyleSheet()
        data = self._parse_content(content)
        
        # Title with purple/maroon styling (different from other documents)
        title_style = ParagraphStyle(
            'StatementTitle',
            parent=styles['Heading1'],
            fontSize=22,
            textColor=HexColor('#6a1b9a'),  # Deep purple for legal document
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        story.append(Paragraph("CLAIMANT STATEMENT", title_style))
        
        # Subtitle with legal document feel
        story.append(Paragraph("Formal Statement of Events - Under Oath", ParagraphStyle(
            'Subtitle', parent=styles['Normal'], fontSize=11, alignment=TA_CENTER, 
            spaceAfter=25, textColor=HexColor('#6a1b9a'), fontStyle='italic'
        )))
        
        # Extract data
        data = self._parse_content(content)
        
        # Statement header
        header_data = [
            ("Claim Number:", claim_id),
            ("Statement Date:", created_date.strftime("%d/%m/%Y")),
            ("Statement Taken By:", data.get("Statement Taken By", "N/A")),
        ]
        story.append(self._create_field_table(header_data))
        
        # Claimant information
        story.append(Spacer(1, 0.25*inch))
        statement_section_style = ParagraphStyle(
            'StatementSection',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=HexColor('#6a1b9a'),  # Purple to match header
            spaceAfter=8,
            spaceBefore=5,
            fontName='Helvetica-Bold',
            borderWidth=2,
            borderColor=HexColor('#6a1b9a'),
            borderPadding=6
        )
        story.append(Paragraph("<b>STATEMENT OF</b>", statement_section_style))
        claimant_name = data.get("STATEMENT OF", data.get("Name", "N/A"))
        claimant_data = [
            ("Name:", claimant_name),
            ("Address:", data.get("Address", "N/A")),
            ("Contact:", data.get("Contact", "N/A")),
            ("Date of Birth:", data.get("Date of Birth", "N/A")),
            ("Driver Licence Number:", data.get("Driver Licence Number", "N/A")),
        ]
        story.append(self._create_field_table(claimant_data))
        
        # Incident details
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>INCIDENT DETAILS</b>", statement_section_style))
        incident_data = [
            ("Date/Time:", data.get("INCIDENT DATE", "N/A")),
            ("Location:", data.get("LOCATION", "N/A")),
        ]
        story.append(self._create_field_table(incident_data))
        
        # Statement narrative
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>STATEMENT</b>", statement_section_style))
        narrative = self._extract_narrative(content)
        narrative_style = ParagraphStyle(
            'Narrative',
            parent=styles['Normal'],
            fontSize=10,
            leading=16,
            alignment=TA_JUSTIFY,
            leftIndent=0.2*inch,
            rightIndent=0.2*inch
        )
        story.append(Paragraph(narrative.replace('\n', '<br/>'), narrative_style))
        
        # Declaration and signature
        story.append(Spacer(1, 0.3*inch))
        declaration_style = ParagraphStyle(
            'Declaration',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            fontStyle='italic',
            textColor=grey
        )
        story.append(Paragraph("I confirm that the above statement is true and accurate to the best of my knowledge and belief.", declaration_style))
        
        story.append(Spacer(1, 0.4*inch))
        sig_data = [
            ["", ""],
            ["Signature:", "_________________________"],
            ["Print Name:", claimant_name],
            ["Date:", created_date.strftime("%d/%m/%Y")],
            ["Witnessed By:", data.get("Witnessed By", "N/A")],
        ]
        sig_table = Table(sig_data, colWidths=[2*inch, 4*inch])
        sig_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('TOPPADDING', (1, 1), (1, 1), 20),
            ('GRID', (0, 0), (-1, 3), 0.5, grey),
        ]))
        story.append(sig_table)
        
        return story
    
    def _create_police_report_pdf(self, content: str, claim_id: str, doc_id: str,
                                  created_date: datetime, metadata: dict) -> list:
        """Create professional Australian police report PDF with official format."""
        story = []
        styles = getSampleStyleSheet()
        
        # Extract police force name from content
        data = self._parse_content(content)
        police_force = data.get("Station", "Australian Police Force").split(" - ")[-1] if " - " in data.get("Station", "") else "Australian Police Force"
        
        # Official government document title
        title_style = ParagraphStyle(
            'PoliceTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=HexColor('#003366'),
            spaceAfter=5,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        story.append(Paragraph("POLICE INCIDENT REPORT", title_style))
        
        subtitle_style = ParagraphStyle(
            'Subtitle',
            parent=styles['Normal'],
            fontSize=11,
            alignment=TA_CENTER,
            spaceAfter=20,
            textColor=HexColor('#003366')
        )
        story.append(Paragraph(f"{police_force}", subtitle_style))
        
        # Official document notice
        notice_style = ParagraphStyle(
            'Notice',
            parent=styles['Normal'],
            fontSize=8,
            alignment=TA_CENTER,
            spaceAfter=15,
            fontStyle='italic',
            textColor=grey
        )
        story.append(Paragraph("Official Law Enforcement Document - Confidential", notice_style))
        
        # Extract data
        data = self._parse_content(content)
        
        # Report header in official format
        event_num = data.get("Event Number", "N/A")
        header_data = [
            ("Event Number:", event_num),
            ("Report Date:", created_date.strftime("%d/%m/%Y")),
            ("Time:", created_date.strftime("%I:%M %p")),
            ("Officer:", data.get("Officer", "N/A")),
            ("Badge Number:", data.get("Badge Number", "N/A")),
            ("Station:", data.get("Station", "N/A")),
        ]
        
        # Create official-looking header table with borders
        header_table = Table([[label, value] for label, value in header_data], colWidths=[2*inch, 4*inch])
        header_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('BACKGROUND', (0, 0), (0, -1), HexColor('#e8f4f8')),
            ('GRID', (0, 0), (-1, -1), 1, HexColor('#003366')),
        ]))
        story.append(header_table)
        
        # Incident details section
        story.append(Spacer(1, 0.25*inch))
        section_header_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=HexColor('#003366'),
            spaceAfter=10,
            spaceBefore=8,
            fontName='Helvetica-Bold',
            borderWidth=2,
            borderColor=HexColor('#003366'),
            borderPadding=6
        )
        story.append(Paragraph("<b>INCIDENT DETAILS</b>", section_header_style))
        
        incident_data = [
            ("Date/Time:", data.get("Date/Time", "N/A")),
            ("Location:", data.get("Location", "N/A")),
            ("Type:", data.get("Type", "N/A")),
            ("Weather Conditions:", data.get("Weather Conditions", data.get("Weather", "N/A"))),
            ("Road Surface:", data.get("Road Surface", data.get("Road Conditions", "N/A"))),
            ("Lighting Conditions:", data.get("Lighting Conditions", data.get("Lighting", "N/A"))),
            ("Traffic Conditions:", data.get("Traffic Conditions", "N/A")),
        ]
        story.append(self._create_field_table(incident_data))
        
        # Vehicles involved section
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>VEHICLES INVOLVED</b>", section_header_style))
        
        # Parse vehicles from content
        vehicles_text = self._extract_vehicles_section(content)
        vehicle_style = ParagraphStyle(
            'Vehicle',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            leftIndent=0.2*inch,
            spaceAfter=8
        )
        story.append(Paragraph(vehicles_text.replace('\n', '<br/>'), vehicle_style))
        
        # Narrative section
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>NARRATIVE</b>", section_header_style))
        narrative = self._extract_narrative(content)
        narrative_style = ParagraphStyle(
            'Narrative',
            parent=styles['Normal'],
            fontSize=10,
            leading=16,
            alignment=TA_JUSTIFY,
            leftIndent=0.1*inch,
            rightIndent=0.1*inch
        )
        story.append(Paragraph(narrative.replace('\n', '<br/>'), narrative_style))
        
        # Charges/Violations
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>CHARGES/VIOLATIONS</b>", section_header_style))
        charges = data.get("CHARGES/VIOLATIONS", data.get("CHARGES", "None"))
        story.append(Paragraph(charges, styles['Normal']))
        
        # Officer signature section
        story.append(Spacer(1, 0.5*inch))
        sig_data = [
            ["", ""],
            ["Rank:", data.get("Rank", "N/A")],
            ["Name:", data.get("Name", data.get("Officer", "N/A"))],
            ["Signature:", "_________________________"],
            ["Date:", created_date.strftime("%d/%m/%Y")],
        ]
        sig_table = Table(sig_data, colWidths=[1.5*inch, 3.5*inch])
        sig_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('TOPPADDING', (1, 3), (1, 3), 20),
            ('GRID', (0, 0), (-1, -1), 0.5, grey),
        ]))
        story.append(sig_table)
        
        return story
    
    def _create_repair_quote_pdf(self, content: str, claim_id: str, doc_id: str,
                                 created_date: datetime, metadata: dict) -> list:
        """Create professional Australian repair quote PDF."""
        story = []
        styles = getSampleStyleSheet()
        data = self._parse_content(content)
        
        # Extract repairer name
        repairer = data.get("REPAIRER", "Auto Repair Shop")
        
        # Title with business styling
        title_style = ParagraphStyle(
            'QuoteTitle',
            parent=styles['Heading1'],
            fontSize=22,
            textColor=HexColor('#2c3e50'),
            spaceAfter=8,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        story.append(Paragraph("REPAIR QUOTE", title_style))
        
        # Repairer name
        story.append(Paragraph(repairer, ParagraphStyle(
            'Repairer', parent=styles['Normal'], fontSize=14, alignment=TA_CENTER, 
            textColor=HexColor('#2c3e50'), spaceAfter=20, fontName='Helvetica-Bold'
        )))
        
        # Extract data
        data = self._parse_content(content)
        
        # Quote header
        header_data = [
            ("Quote Number:", data.get("Quote Number", "N/A")),
            ("Date:", created_date.strftime("%d/%m/%Y")),
            ("Claim Number:", claim_id),
        ]
        story.append(self._create_field_table(header_data))
        
        # Repairer information
        story.append(Spacer(1, 0.25*inch))
        quote_section_style = ParagraphStyle(
            'QuoteSection',
            parent=styles['Heading2'],
            fontSize=11,
            textColor=HexColor('#2c3e50'),
            spaceAfter=8,
            spaceBefore=5,
            fontName='Helvetica-Bold',
            borderWidth=1,
            borderColor=HexColor('#2c3e50'),
            borderPadding=5
        )
        story.append(Paragraph("<b>REPAIRER INFORMATION</b>", quote_section_style))
        repairer_data = [
            ("Business Name:", data.get("REPAIRER", "N/A")),
            ("Address:", data.get("Address", "N/A")),
            ("ABN:", data.get("ABN", "N/A")),
            ("Phone:", data.get("Phone", "N/A")),
            ("Email:", data.get("Email", "N/A")),
        ]
        story.append(self._create_field_table(repairer_data))
        
        # Vehicle information
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>VEHICLE INFORMATION</b>", quote_section_style))
        vehicle_data = [
            ("Make/Model:", data.get("Make/Model", "N/A")),
            ("Registration:", data.get("Registration", "N/A")),
            ("VIN:", data.get("VIN", "N/A")),
        ]
        story.append(self._create_field_table(vehicle_data))
        
        # Damage assessment and pricing
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>DAMAGE ASSESSMENT & PRICING</b>", quote_section_style))
        
        # Create pricing table
        pricing_data = [
            ["Item", "Description", "Amount"],
            ["Labour", self._extract_labour_info(content), self._extract_amount(content, "labour")],
            ["Parts", self._extract_parts_info(content), self._extract_amount(content, "parts")],
            ["", "", ""],
            ["Subtotal", "", self._extract_amount(content, "subtotal")],
            ["GST", "", self._extract_amount(content, "gst")],
            ["TOTAL", "", f"<b>{self._extract_amount(content, 'total')}</b>"],
        ]
        
        pricing_table = Table(pricing_data, colWidths=[1.5*inch, 3*inch, 1.5*inch])
        pricing_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#2c3e50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('TOPPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -2), white),
            ('GRID', (0, 0), (-1, -1), 1, HexColor('#bdc3c7')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 13),
            ('BACKGROUND', (0, -1), (-1, -1), HexColor('#ecf0f1')),
            ('TOPPADDING', (0, -1), (-1, -1), 10),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 10),
        ]))
        story.append(pricing_table)
        
        # Validity - Australian format
        story.append(Spacer(1, 0.3*inch))
        validity_date = data.get('VALID UNTIL', 'N/A')
        if validity_date != 'N/A' and '/' not in validity_date:
            # Convert YYYY-MM-DD to DD/MM/YYYY if needed
            try:
                from datetime import datetime
                dt = datetime.strptime(validity_date, '%Y-%m-%d')
                validity_date = dt.strftime('%d/%m/%Y')
            except:
                pass
        validity_style = ParagraphStyle('Validity', parent=styles['Normal'], fontSize=10, fontStyle='italic', textColor=grey)
        story.append(Paragraph(f"<b>Valid Until:</b> {validity_date}", validity_style))
        
        # Signature
        story.append(Spacer(1, 0.5*inch))
        sig_data = [
            ["", ""],
            ["Authorized By:", data.get("AUTHORISED BY", "N/A")],
            ["Signature:", "_________________________"],
            ["Date:", created_date.strftime("%d/%m/%Y")],
        ]
        sig_table = Table(sig_data, colWidths=[2*inch, 4*inch])
        sig_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('TOPPADDING', (1, 2), (1, 2), 20),
            ('GRID', (0, 0), (-1, -1), 0.5, grey),
        ]))
        story.append(sig_table)
        
        return story
    
    def _create_generic_pdf(self, content: str, doc_type: str, claim_id: str, 
                            doc_id: str, created_date: datetime, metadata: dict) -> list:
        """Create generic professional PDF."""
        story = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=self.company_color,
            spaceAfter=20,
            alignment=TA_CENTER
        )
        story.append(Paragraph(doc_type.upper(), title_style))
        
        # Document info
        info_data = [
            ("Document ID", doc_id),
            ("Claim ID", claim_id),
            ("Created", created_date.strftime("%Y-%m-%d %H:%M")),
        ]
        story.append(self._create_field_table(info_data))
        
        # Content
        story.append(Spacer(1, 0.3*inch))
        content_style = ParagraphStyle(
            'Content',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            alignment=TA_LEFT
        )
        
        # Process content into paragraphs
        paragraphs = content.split('\n\n')
        for para in paragraphs:
            if para.strip():
                para_clean = para.strip().replace('\n', '<br/>')
                para_clean = self._escape_html(para_clean)
                story.append(Paragraph(para_clean, content_style))
                story.append(Spacer(1, 0.15*inch))
        
        return story
    
    def _create_section_header(self, text: str) -> Paragraph:
        """Create a section header."""
        style = ParagraphStyle(
            'SectionHeader',
            parent=getSampleStyleSheet()['Heading2'],
            fontSize=12,
            textColor=self.company_color,
            spaceAfter=8,
            spaceBefore=12,
            fontName='Helvetica-Bold',
            borderWidth=1,
            borderColor=self.company_color,
            borderPadding=5
        )
        return Paragraph(f"<b>{text}</b>", style)
    
    def _create_field_table(self, fields: list, col_widths=None) -> Table:
        """Create a professional field table."""
        if col_widths is None:
            col_widths = [2*inch, 4*inch]
        
        data = [[label + ":", value] for label, value in fields]
        table = Table(data, colWidths=col_widths)
        
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#e0e0e0')),
        ]))
        
        return table
    
    def _create_signature_section(self, date: datetime, label: str = "Signature") -> Table:
        """Create signature section."""
        data = [
            ["", ""],
            [f"{label}:", "_________________________"],
            ["Date:", date.strftime("%Y-%m-%d")],
        ]
        table = Table(data, colWidths=[2*inch, 3*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('TOPPADDING', (1, 1), (1, 1), 20),
        ]))
        return table
    
    def _parse_content(self, content: str) -> dict:
        """Parse content to extract key-value pairs."""
        data = {}
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            if ':' in line and len(line) < 100:
                parts = line.split(':', 1)
                if len(parts) == 2:
                    key = parts[0].strip()
                    value = parts[1].strip()
                    data[key] = value
        
        return data
    
    def _extract_narrative(self, content: str) -> str:
        """Extract narrative/statement text."""
        # Look for STATEMENT: or NARRATIVE: sections
        narrative_match = re.search(r'(?:STATEMENT|NARRATIVE):\s*(.+?)(?:\n\n|\n[A-Z]{2,}:|$)', content, re.DOTALL | re.IGNORECASE)
        if narrative_match:
            return narrative_match.group(1).strip()
        
        # Fallback: get text after first few lines
        lines = content.split('\n')
        start_idx = 0
        for i, line in enumerate(lines):
            if ':' in line and len(line) < 50:
                start_idx = i + 1
            elif len(line) > 50:
                break
        
        narrative = '\n'.join(lines[start_idx:]).strip()
        return narrative[:1000] if len(narrative) > 1000 else narrative
    
    def _extract_vehicles_section(self, content: str) -> str:
        """Extract vehicles section from police report."""
        # Try multiple patterns
        patterns = [
            r'VEHICLES INVOLVED:(.+?)(?:\n\n[A-Z]{2,}:|$)',
            r'VEHICLES INVOLVED:\s*(.+?)(?:\n\n[A-Z]{2,}:|$)',
            r'Vehicle 1:(.+?)(?:\n\n[A-Z]{2,}:|$)',
        ]
        for pattern in patterns:
            match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
            if match:
                vehicles_text = match.group(1).strip()
                # Clean up and format
                vehicles_text = vehicles_text.replace('\n-', '\n•').replace('Vehicle 1:', '<b>Vehicle 1:</b>').replace('Vehicle 2:', '<b>Vehicle 2:</b>')
                return vehicles_text
        # Fallback: extract vehicle info from parsed content
        data = self._parse_content(content)
        vehicle_text = ""
        for key, value in data.items():
            if 'vehicle' in key.lower() or 'registration' in key.lower() or 'driver' in key.lower():
                vehicle_text += f"{key}: {value}\n"
        return vehicle_text if vehicle_text else "Vehicle details not available"
    
    def _extract_labour_info(self, content: str) -> str:
        """Extract labour information."""
        match = re.search(r'LABOUR:?\s*(.+?)(?:\n\n|PARTS:|$)', content, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()[:100]
        return "Labour charges"
    
    def _extract_parts_info(self, content: str) -> str:
        """Extract parts information."""
        match = re.search(r'PARTS:?\s*(.+?)(?:\n\n|TOTAL|$)', content, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()[:100]
        return "Parts and materials"
    
    def _extract_amount(self, content: str, amount_type: str) -> str:
        """Extract monetary amounts."""
        patterns = {
            'total': r'TOTAL[^$]*\$([0-9,]+\.?[0-9]*)',
            'gst': r'GST[^$]*\$([0-9,]+\.?[0-9]*)',
            'subtotal': r'SUBTOTAL[^$]*\$([0-9,]+\.?[0-9]*)',
            'labour': r'LABOUR[^$]*\$([0-9,]+\.?[0-9]*)',
            'parts': r'PARTS[^$]*\$([0-9,]+\.?[0-9]*)',
        }
        
        pattern = patterns.get(amount_type.lower(), r'\$([0-9,]+\.?[0-9]*)')
        matches = re.findall(pattern, content, re.IGNORECASE)
        if matches:
            return f"${matches[-1]}"
        return "$0.00"
    
    def _create_third_party_statement_pdf(self, content: str, claim_id: str, doc_id: str,
                                         created_date: datetime, metadata: dict) -> list:
        """Create third party statement PDF with teal/green styling (different from claimant)."""
        story = []
        styles = getSampleStyleSheet()
        data = self._parse_content(content)
        
        # Title with teal/green styling (distinct from claimant statement)
        title_style = ParagraphStyle(
            'ThirdPartyTitle',
            parent=styles['Heading1'],
            fontSize=22,
            textColor=HexColor('#00695c'),  # Teal green
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        story.append(Paragraph("THIRD PARTY STATEMENT", title_style))
        
        # Subtitle
        story.append(Paragraph("Witness Statement - Motor Vehicle Incident", ParagraphStyle(
            'Subtitle', parent=styles['Normal'], fontSize=11, alignment=TA_CENTER, 
            spaceAfter=25, textColor=HexColor('#00695c'), fontStyle='italic'
        )))
        
        # Statement header
        header_data = [
            ("Claim Number:", claim_id),
            ("Statement Date:", created_date.strftime("%d/%m/%Y")),
            ("Statement Taken By:", data.get("Statement Taken By", "N/A")),
        ]
        story.append(self._create_field_table(header_data))
        
        # Third party information
        story.append(Spacer(1, 0.25*inch))
        third_party_section_style = ParagraphStyle(
            'ThirdPartySection',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=HexColor('#00695c'),  # Teal green
            spaceAfter=8,
            spaceBefore=5,
            fontName='Helvetica-Bold',
            borderWidth=2,
            borderColor=HexColor('#00695c'),
            borderPadding=6
        )
        story.append(Paragraph("<b>STATEMENT OF</b>", third_party_section_style))
        third_party_name = data.get("STATEMENT OF", data.get("Name", "N/A"))
        third_party_data = [
            ("Name:", third_party_name),
            ("Address:", data.get("Address", "N/A")),
            ("Contact:", data.get("Contact", "N/A")),
            ("Driver Licence Number:", data.get("Driver Licence Number", "N/A")),
            ("Vehicle Registration:", data.get("Vehicle Registration", "N/A")),
        ]
        story.append(self._create_field_table(third_party_data))
        
        # Incident details
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>INCIDENT DETAILS</b>", third_party_section_style))
        incident_data = [
            ("Date/Time:", data.get("INCIDENT DATE", "N/A")),
            ("Location:", data.get("LOCATION", "N/A")),
        ]
        story.append(self._create_field_table(incident_data))
        
        # Statement narrative
        story.append(Spacer(1, 0.25*inch))
        story.append(Paragraph("<b>STATEMENT</b>", third_party_section_style))
        narrative = self._extract_narrative(content)
        narrative_style = ParagraphStyle(
            'Narrative',
            parent=styles['Normal'],
            fontSize=10,
            leading=16,
            alignment=TA_JUSTIFY,
            leftIndent=0.2*inch,
            rightIndent=0.2*inch
        )
        story.append(Paragraph(narrative.replace('\n', '<br/>'), narrative_style))
        
        # Declaration and signature
        story.append(Spacer(1, 0.3*inch))
        declaration_style = ParagraphStyle(
            'Declaration',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            fontStyle='italic',
            textColor=grey
        )
        story.append(Paragraph("I confirm that the above statement is true and accurate to the best of my knowledge and belief.", declaration_style))
        
        story.append(Spacer(1, 0.4*inch))
        sig_data = [
            ["", ""],
            ["Signature:", "_________________________"],
            ["Print Name:", third_party_name],
            ["Date:", created_date.strftime("%d/%m/%Y")],
            ["Witnessed By:", data.get("Witnessed By", "N/A")],
        ]
        sig_table = Table(sig_data, colWidths=[2*inch, 4*inch])
        sig_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('TOPPADDING', (1, 1), (1, 1), 20),
            ('GRID', (0, 0), (-1, 3), 0.5, grey),
        ]))
        story.append(sig_table)
        
        return story
    
    def _create_correspondence_pdf(self, content: str, claim_id: str, doc_id: str,
                                   created_date: datetime, metadata: dict) -> list:
        """Create email/correspondence PDF with email client styling."""
        story = []
        styles = getSampleStyleSheet()
        data = self._parse_content(content)
        
        # Email-style header
        email_header_style = ParagraphStyle(
            'EmailHeader',
            parent=styles['Normal'],
            fontSize=11,
            leading=16,
            spaceAfter=15
        )
        
        # Extract email fields
        from_addr = data.get("From", "N/A")
        to_addr = data.get("To", "N/A")
        subject = data.get("Subject", data.get("Re:", "N/A"))
        date_str = data.get("Date", created_date.strftime("%d/%m/%Y %I:%M %p"))
        
        email_info = f"""
        <b>From:</b> {from_addr}<br/>
        <b>To:</b> {to_addr}<br/>
        <b>Date:</b> {date_str}<br/>
        <b>Subject:</b> {subject}<br/>
        <b>Claim:</b> {claim_id}
        """
        story.append(Paragraph(email_info, email_header_style))
        
        story.append(Spacer(1, 0.2*inch))
        
        # Email body
        body_text = self._extract_narrative(content)
        if not body_text or len(body_text) < 50:
            # Try to get the full content after headers
            lines = content.split('\n')
            body_start = 0
            for i, line in enumerate(lines):
                if 'Dear' in line or 'Hi' in line or 'Regards' in line:
                    body_start = i
                    break
            body_text = '\n'.join(lines[body_start:])
        
        body_style = ParagraphStyle(
            'EmailBody',
            parent=styles['Normal'],
            fontSize=10,
            leading=16,
            leftIndent=0.1*inch,
            rightIndent=0.1*inch
        )
        story.append(Paragraph(body_text.replace('\n', '<br/>'), body_style))
        
        return story
    
    def _create_call_transcript_pdf(self, content: str, claim_id: str, doc_id: str,
                                    created_date: datetime, metadata: dict) -> list:
        """Create call transcript PDF with conversation-style formatting."""
        story = []
        styles = getSampleStyleSheet()
        data = self._parse_content(content)
        
        # Call header info
        call_id = data.get("Call ID", "N/A")
        duration = data.get("Duration", "N/A")
        participants = data.get("PARTICIPANTS", "")
        
        header_info = f"""
        <b>Call ID:</b> {call_id}<br/>
        <b>Date/Time:</b> {created_date.strftime("%d/%m/%Y %I:%M %p")}<br/>
        <b>Duration:</b> {duration}<br/>
        <b>Claim:</b> {claim_id}<br/>
        <b>Participants:</b> {participants}
        """
        
        header_style = ParagraphStyle(
            'CallHeader',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            spaceAfter=20,
            backColor=HexColor('#fff3e0'),  # Light orange background
            borderWidth=1,
            borderColor=HexColor('#ff6f00'),
            borderPadding=10
        )
        story.append(Paragraph(header_info, header_style))
        
        story.append(Spacer(1, 0.2*inch))
        
        # Transcript content with speaker formatting
        transcript_text = self._extract_narrative(content)
        if not transcript_text:
            transcript_text = content
        
        # Format speakers differently
        transcript_style = ParagraphStyle(
            'Transcript',
            parent=styles['Normal'],
            fontSize=10,
            leading=18,
            leftIndent=0.2*inch
        )
        
        # Parse and format transcript lines
        lines = transcript_text.split('\n')
        formatted_lines = []
        for line in lines:
            line = line.strip()
            if line.startswith('Agent:') or line.startswith('Caller:'):
                formatted_lines.append(f"<b>{line}</b>")
            elif line and not line.startswith('['):
                formatted_lines.append(line)
        
        story.append(Paragraph('<br/>'.join(formatted_lines), transcript_style))
        
        return story
    
    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters."""
        return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    
    def get_pdf_path(self, claim_id: str, document_id: str) -> str:
        """Get the expected PDF path for a document."""
        # Check in-memory cache first
        if hasattr(self, '_pdf_cache'):
            cache_key = f"{claim_id}:{document_id}"
            if cache_key in self._pdf_cache:
                return f"memory:{claim_id}:{document_id}"
        
        # Fall back to file system
        claim_dir = os.path.join(self.output_dir, claim_id)
        if os.path.exists(claim_dir):
            try:
                for filename in os.listdir(claim_dir):
                    if filename.startswith(document_id) and filename.endswith('.pdf'):
                        return os.path.join(claim_dir, filename)
            except (OSError, PermissionError):
                pass
        return None
    
    def get_pdf_bytes(self, claim_id: str, document_id: str) -> bytes:
        """Get PDF bytes from memory cache."""
        if hasattr(self, '_pdf_cache'):
            cache_key = f"{claim_id}:{document_id}"
            if cache_key in self._pdf_cache:
                return self._pdf_cache[cache_key]
        
        # Fall back to reading from file
        pdf_path = self.get_pdf_path(claim_id, document_id)
        if pdf_path and os.path.exists(pdf_path) and not pdf_path.startswith("memory:"):
            try:
                with open(pdf_path, 'rb') as f:
                    return f.read()
            except (OSError, PermissionError):
                pass
        
        return None
