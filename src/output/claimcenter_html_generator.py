"""
ClaimCenter-style HTML generator for claim dossiers.
Creates an HTML interface that mimics Guidewire ClaimCenter's look and feel.
"""
from datetime import datetime
from typing import Dict, Any, List
import os
import json
import html

from src.models import ClaimDossier, Recommendation, Gap, Conflict, Risk


class ClaimCenterHTMLGenerator:
    """Generates ClaimCenter-style HTML interfaces."""
    
    def __init__(self):
        self.template_dir = os.path.join(os.path.dirname(__file__), "templates")
        # Try to create template directory, but handle read-only filesystems (e.g., Vercel)
        try:
            os.makedirs(self.template_dir, exist_ok=True)
        except (OSError, PermissionError):
            # On serverless platforms like Vercel, filesystem may be read-only
            # This is okay - we don't actually need to write templates
            pass
    
    def generate_html(self, dossier: ClaimDossier, base_url: str = "") -> str:
        """Generate complete HTML page with ClaimCenter styling."""
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LiabilityIQ - Claim {dossier.claim_id} | ClaimCenter</title>
    <style>
        {self._get_css()}
    </style>
</head>
<body>
    {self._generate_header(dossier.claim_id)}
    {self._generate_glance_strip(dossier)}
    {self._generate_executive_summary(dossier)}
    {self._generate_tabs()}
    {self._generate_content(dossier)}
    <div id="copy-toast" class="copy-toast">Copied!</div>
    {self._get_javascript()}
</body>
</html>"""
        
        return html
    
    def _get_css(self) -> str:
        """Get ClaimCenter-style CSS."""
        return """
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            font-size: 13px;
            color: #333;
            background-color: #f5f5f5;
            line-height: 1.5;
        }
        
        /* Header */
        .cc-header {
            background: linear-gradient(to bottom, #1e3a5f 0%, #2a4a6f 100%);
            color: white;
            padding: 12px 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border-bottom: 1px solid #1a2f4f;
        }
        
        .cc-header-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }
        
        .cc-logo {
            font-size: 18px;
            font-weight: 600;
            display: flex;
            align-items: center;
        }
        
        .cc-logo::before {
            content: "";
            margin-right: 8px;
            font-size: 20px;
        }
        
        .cc-claim-info {
            display: flex;
            gap: 20px;
            font-size: 12px;
        }
        
        .cc-claim-info span {
            opacity: 0.9;
        }
        
        .cc-claim-info strong {
            font-weight: 600;
            margin-right: 4px;
        }
        
        /* At-a-glance strip */
        .glance-strip {
            display: flex;
            flex-wrap: wrap;
            gap: 0;
            background: white;
            border-bottom: 1px solid #ddd;
            padding: 10px 20px;
            font-size: 13px;
            box-shadow: 0 1px 2px rgba(0,0,0,0.05);
        }
        .glance-item {
            flex: 1;
            min-width: 140px;
            padding: 8px 16px;
            border-right: 1px solid #eee;
        }
        .glance-item:last-child { border-right: none; }
        .glance-item.glance-status { min-width: 160px; font-weight: 600; }
        .glance-item.glance-next { flex: 1.5; min-width: 200px; }
        .glance-label {
            display: block;
            font-size: 11px;
            text-transform: uppercase;
            color: #666;
            margin-bottom: 2px;
        }
        .glance-value { font-weight: 500; color: #333; }
        
        /* Executive summary — one line */
        .executive-summary {
            background: #f0f4f8;
            padding: 10px 20px;
            font-size: 13px;
            color: #333;
            border-bottom: 1px solid #e2e8f0;
        }
        .executive-summary-text { font-weight: 500; }
        
        /* Collapsible sections */
        .collapsible-header {
            cursor: pointer;
            padding: 10px 12px;
            background: #f8f9fa;
            border-radius: 4px;
            margin-bottom: 0;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-weight: 600;
            font-size: 13px;
            color: #1e3a5f;
            user-select: none;
        }
        .collapsible-header:hover { background: #e9ecef; }
        .collapsible-header::after {
            content: "▼";
            font-size: 10px;
            color: #666;
            transition: transform 0.2s;
        }
        .collapsible-header.collapsed::after { transform: rotate(-90deg); }
        .collapsible-body {
            padding: 12px;
            border: 1px solid #eee;
            border-top: none;
            border-radius: 0 0 4px 4px;
            background: #fafafa;
        }
        .collapsible-body.collapsed { display: none; }
        
        /* Tabs */
        .cc-tabs {
            background: white;
            border-bottom: 2px solid #1e3a5f;
            display: flex;
            padding: 0 20px;
            box-shadow: 0 2px 2px rgba(0,0,0,0.05);
        }
        
        .cc-tab {
            padding: 12px 20px;
            cursor: pointer;
            border: none;
            background: none;
            color: #666;
            font-size: 13px;
            font-weight: 500;
            border-bottom: 3px solid transparent;
            transition: all 0.2s;
            position: relative;
            top: 2px;
        }
        
        .cc-tab:hover {
            color: #1e3a5f;
            background-color: #f8f9fa;
        }
        
        .cc-tab.active {
            color: #1e3a5f;
            border-bottom-color: #1e3a5f;
            font-weight: 600;
        }
        
        /* Content */
        .cc-content {
            padding: 20px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .cc-tab-content {
            display: none;
        }
        
        .cc-tab-content.active {
            display: block;
        }
        
        /* Panels */
        .cc-panel {
            background: white;
            border: 1px solid #ddd;
            border-radius: 4px;
            margin-bottom: 20px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        }
        
        .cc-panel-header {
            background: linear-gradient(to bottom, #f8f9fa 0%, #e9ecef 100%);
            padding: 12px 16px;
            border-bottom: 1px solid #ddd;
            font-weight: 600;
            font-size: 14px;
            color: #1e3a5f;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .cc-panel-body {
            padding: 16px;
        }
        
        /* Readiness Score */
        .readiness-score {
            display: flex;
            align-items: center;
            gap: 20px;
            padding: 20px;
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            border-radius: 6px;
            margin-bottom: 20px;
        }
        
        .readiness-circle {
            width: 120px;
            height: 120px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 32px;
            font-weight: 700;
            color: white;
            flex-shrink: 0;
        }
        
        .readiness-circle.high {
            background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
        }
        
        .readiness-circle.medium {
            background: linear-gradient(135deg, #ffc107 0%, #ff9800 100%);
        }
        
        .readiness-circle.low {
            background: linear-gradient(135deg, #dc3545 0%, #c82333 100%);
        }
        
        .readiness-details {
            flex: 1;
        }
        
        .readiness-details h2 {
            font-size: 24px;
            margin-bottom: 8px;
            color: #1e3a5f;
        }
        
        .readiness-metrics {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 16px;
            margin-top: 12px;
        }
        
        .readiness-metric {
            text-align: center;
            padding: 12px;
            background: white;
            border-radius: 4px;
            border: 1px solid #e0e0e0;
        }
        
        .readiness-metric-label {
            font-size: 11px;
            color: #666;
            text-transform: uppercase;
            margin-bottom: 4px;
        }
        
        .readiness-metric-value {
            font-size: 20px;
            font-weight: 600;
            color: #1e3a5f;
        }
        
        /* Tables */
        .cc-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }
        
        .cc-table th {
            background: #f8f9fa;
            padding: 10px 12px;
            text-align: left;
            font-weight: 600;
            color: #1e3a5f;
            border-bottom: 2px solid #ddd;
            font-size: 12px;
            text-transform: uppercase;
        }
        
        .cc-table td {
            padding: 10px 12px;
            border-bottom: 1px solid #eee;
        }
        
        .cc-table tr:hover {
            background-color: #f8f9fa;
        }
        
        /* Badges */
        .cc-badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
        }
        
        .cc-badge.high {
            background-color: #dc3545;
            color: white;
        }
        
        .cc-badge.medium {
            background-color: #ffc107;
            color: #333;
        }
        
        .cc-badge.low {
            background-color: #6c757d;
            color: white;
        }
        
        .cc-badge.success {
            background-color: #28a745;
            color: white;
        }
        
        /* One-click copy buttons */
        .one-click-actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
        .btn-copy {
            padding: 6px 12px; font-size: 12px; border: 1px solid #1e3a5f; background: #fff; color: #1e3a5f;
            border-radius: 4px; cursor: pointer; font-weight: 500;
        }
        .btn-copy:hover { background: #f0f4f8; }
        .copy-toast { position: fixed; bottom: 20px; right: 20px; background: #1e3a5f; color: #fff; padding: 10px 16px; border-radius: 4px; font-size: 13px; z-index: 9999; display: none; }
        .copy-toast.show { display: block; animation: fadeOut 2s ease 0.5s forwards; }
        @keyframes fadeOut { to { opacity: 0; } }
        .copy-target { position: absolute; left: -9999px; width: 1px; height: 1px; }
        
        /* Timeline */
        .cc-timeline {
            position: relative;
            padding-left: 30px;
        }
        
        .cc-timeline::before {
            content: "";
            position: absolute;
            left: 8px;
            top: 0;
            bottom: 0;
            width: 2px;
            background: #ddd;
        }
        
        .cc-timeline-item {
            position: relative;
            margin-bottom: 20px;
            padding-left: 20px;
        }
        
        .cc-timeline-item::before {
            content: "";
            position: absolute;
            left: -24px;
            top: 4px;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: #1e3a5f;
            border: 2px solid white;
            box-shadow: 0 0 0 2px #ddd;
        }
        
        .cc-timeline-date {
            font-weight: 600;
            color: #1e3a5f;
            margin-bottom: 4px;
        }
        
        .cc-timeline-content {
            color: #666;
            font-size: 12px;
        }
        
        /* Action Buttons */
        .cc-button {
            padding: 8px 16px;
            border: none;
            border-radius: 4px;
            font-size: 13px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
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
        
        /* Facts Grid */
        .facts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 16px;
        }
        
        .fact-card {
            background: #f8f9fa;
            padding: 12px;
            border-radius: 4px;
            border-left: 3px solid #1e3a5f;
        }
        
        .fact-label {
            font-size: 11px;
            color: #666;
            text-transform: uppercase;
            margin-bottom: 4px;
        }
        
        .fact-value {
            font-size: 14px;
            font-weight: 600;
            color: #1e3a5f;
        }
        
        /* Recommendations */
        .recommendation-item {
            padding: 16px;
            border-left: 4px solid #1e3a5f;
            background: #f8f9fa;
            margin-bottom: 12px;
            border-radius: 4px;
        }
        
        .recommendation-item.high {
            border-left-color: #dc3545;
        }
        
        .recommendation-item.medium {
            border-left-color: #ffc107;
        }
        
        .recommendation-item.low {
            border-left-color: #6c757d;
        }
        
        .recommendation-header {
            display: flex;
            justify-content: space-between;
            align-items: start;
            margin-bottom: 8px;
        }
        
        .recommendation-title {
            font-weight: 600;
            color: #1e3a5f;
            font-size: 14px;
        }
        
        .recommendation-description {
            color: #666;
            margin-bottom: 8px;
            font-size: 12px;
        }
        
        .recommendation-outreach {
            background: white;
            padding: 12px;
            border-radius: 4px;
            margin-top: 8px;
            font-family: 'Courier New', monospace;
            font-size: 11px;
            color: #333;
            white-space: pre-wrap;
        }
        
        /* Score Bars */
        .score-bar {
            height: 8px;
            background: #e9ecef;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 4px;
        }
        
        .score-bar-fill {
            height: 100%;
            background: linear-gradient(90deg, #1e3a5f 0%, #2a4a6f 100%);
            transition: width 0.3s;
        }
        
        .score-bar-fill.high {
            background: linear-gradient(90deg, #28a745 0%, #20c997 100%);
        }
        
        .score-bar-fill.medium {
            background: linear-gradient(90deg, #ffc107 0%, #ff9800 100%);
        }
        
        .score-bar-fill.low {
            background: linear-gradient(90deg, #dc3545 0%, #c82333 100%);
        }
        
        /* Action Center */
        .action-center {
            margin-bottom: 24px;
        }
        
        .action-items {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        
        .action-item {
            display: flex;
            gap: 12px;
            padding: 14px;
            background: white;
            border-radius: 4px;
            border-left: 4px solid #dc3545;
            transition: all 0.2s;
        }
        
        .action-item:hover {
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .action-icon {
            font-size: 24px;
            flex-shrink: 0;
            width: 40px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #fff3cd;
            border-radius: 50%;
        }
        
        .action-content {
            flex: 1;
        }
        
        .action-title {
            font-weight: 600;
            color: #1e3a5f;
            font-size: 14px;
            margin-bottom: 4px;
        }
        
        .action-description {
            color: #666;
            font-size: 12px;
            line-height: 1.5;
        }
        
        .action-outreach {
            margin-top: 8px;
            padding: 8px;
            background: #f8f9fa;
            border-left: 3px solid #1e3a5f;
            border-radius: 2px;
            font-size: 11px;
            color: #555;
        }
        
        .readiness-circle-small {
            width: 60px;
            height: 60px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            font-weight: 700;
            color: white;
            flex-shrink: 0;
        }
        
        .readiness-circle-small.high {
            background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
        }
        
        .readiness-circle-small.medium {
            background: linear-gradient(135deg, #ffc107 0%, #ff9800 100%);
        }
        
        .readiness-circle-small.low {
            background: linear-gradient(135deg, #dc3545 0%, #c82333 100%);
        }
        
        .quick-fact {
            padding: 8px 0;
            border-bottom: 1px solid #eee;
            font-size: 13px;
        }
        
        .quick-fact:last-child {
            border-bottom: none;
        }
        
        .quick-fact strong {
            color: #1e3a5f;
            margin-right: 8px;
        }
        
        /* Enhanced Recommendations */
        .recommendation-action-box {
            background: white;
            border: 2px solid #1e3a5f;
            border-radius: 4px;
            padding: 16px;
            margin-top: 12px;
        }
        
        .recommendation-action-box h4 {
            color: #1e3a5f;
            font-size: 13px;
            margin-bottom: 8px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .recommendation-steps {
            list-style: none;
            padding: 0;
            margin: 0;
        }
        
        .recommendation-steps li {
            padding: 8px 0 8px 24px;
            position: relative;
            color: #333;
            font-size: 12px;
        }
        
        .recommendation-steps li::before {
            content: "→";
            position: absolute;
            left: 0;
            color: #1e3a5f;
            font-weight: bold;
        }
    </style>"""
    
    def _generate_header(self, claim_id: str) -> str:
        """Generate ClaimCenter-style header."""
        return f"""
        <div class="cc-header">
            <div class="cc-header-top">
                <div class="cc-logo">ClaimCenter - LiabilityIQ <span style="font-size: 14px; opacity: 0.8;">AI-Powered Analysis</span></div>
                <div class="cc-claim-info">
                    <span><strong>Claim:</strong> {claim_id}</span>
                    <span><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</span>
                </div>
            </div>
        </div>"""
    
    def _generate_glance_strip(self, dossier: ClaimDossier) -> str:
        """One-line at-a-glance strip: status, liability, critical count, next action."""
        readiness = dossier.readiness_index
        high_gaps = len([g for g in dossier.gaps if g.severity == 'High'])
        high_conflicts = len([c for c in dossier.conflicts if c.severity == 'High'])
        high_recs = [r for r in dossier.recommendations if r.priority == 'High']
        can_proceed = readiness.confidence_level in ['High', 'Medium'] and high_gaps == 0
        
        status_text = "Ready to proceed" if can_proceed else "Action required"
        status_bg = "#d4edda" if can_proceed else "#fff3cd"
        status_color = "#155724" if can_proceed else "#856404"
        
        liability = "—"
        if dossier.liability_assessment:
            liability = dossier.liability_assessment.recommended_liability
        
        critical_count = high_gaps + high_conflicts + len([r for r in dossier.risks if r.severity == 'High'])
        next_action = high_recs[0].action[:50] + "…" if high_recs and len(high_recs[0].action) > 50 else (high_recs[0].action if high_recs else "Review claim")
        
        return f"""
        <div class="glance-strip">
            <div class="glance-item glance-status" style="background:{status_bg};color:{status_color};">
                <span class="glance-label">Status</span>
                <span class="glance-value">{status_text}</span>
            </div>
            <div class="glance-item">
                <span class="glance-label">Liability</span>
                <span class="glance-value">{liability}</span>
            </div>
            <div class="glance-item">
                <span class="glance-label">Critical issues</span>
                <span class="glance-value">{critical_count}</span>
            </div>
            <div class="glance-item glance-next">
                <span class="glance-label">Next</span>
                <span class="glance-value">{next_action}</span>
            </div>
        </div>"""
    
    def _generate_executive_summary(self, dossier: ClaimDossier) -> str:
        """One-line summary so the consultant gets the gist in 5 seconds."""
        liability = "—"
        conf = ""
        if dossier.liability_assessment:
            liability = dossier.liability_assessment.recommended_liability
            conf = f" ({dossier.liability_assessment.confidence_level.lower()} confidence)"
        critical = len([g for g in dossier.gaps if g.severity == "High"]) + len([c for c in dossier.conflicts if c.severity == "High"]) + len([r for r in dossier.risks if r.severity == "High"])
        next_bit = ""
        high_recs = [r for r in dossier.recommendations if r.priority == "High"]
        if high_recs:
            next_bit = f" Next: {high_recs[0].action[:60]}{'…' if len(high_recs[0].action) > 60 else ''}."
        else:
            next_bit = " Next: review liability and proceed."
        summary_line = f"Preliminary liability: {liability}{conf}. {critical} critical issue(s).{next_bit}"
        return f"""
        <div class="executive-summary">
            <span class="executive-summary-text">{summary_line}</span>
        </div>"""
    
    def _generate_tabs(self) -> str:
        """Generate tab navigation — Overview, Liability, Issues, Recommendations, Detail, Evidence."""
        tabs = [
            ("overview", "Overview"),
            ("liability", "Liability"),
            ("issues", "Issues"),
            ("recommendations", "Recommendations"),
            ("detail", "Detail"),
            ("evidence", "Evidence"),
        ]
        
        tab_html = '<div class="cc-tabs">'
        for tab_id, tab_label in tabs:
            active = "active" if tab_id == "overview" else ""
            tab_html += f'<button class="cc-tab {active}" data-tab="{tab_id}" onclick="showTab(\'{tab_id}\')">{tab_label}</button>'
        tab_html += '</div>'
        
        return tab_html
    
    def _generate_content(self, dossier: ClaimDossier) -> str:
        """Generate all tab content — Overview, Liability, Issues, Recommendations, Detail, Evidence."""
        return f"""
    <div class="cc-content">
        {self._generate_overview_tab(dossier)}
        {self._generate_liability_tab(dossier)}
        {self._generate_issues_tab(dossier)}
        {self._generate_recommendations_tab(dossier)}
        {self._generate_detail_tab(dossier)}
        {self._generate_evidence_tab(dossier)}
    </div>"""
    
    def _generate_overview_tab(self, dossier: ClaimDossier) -> str:
        """Generate consultant-focused overview tab with action center."""
        readiness = dossier.readiness_index
        confidence_class = readiness.confidence_level.lower()
        
        high_priority_recs = [r for r in dossier.recommendations if r.priority == 'High']
        
        # Your next steps: max 3 bullets to reduce overwhelm
        next_steps = []
        if high_priority_recs:
            for rec in high_priority_recs[:3]:
                next_steps.append(f"<li>{rec.action}</li>")
        else:
            next_steps.append("<li>Review preliminary liability assessment</li>")
            if dossier.liability_assessment:
                next_steps.append("<li>Confirm evidence supports assessment</li>")
            next_steps.append("<li>Proceed with claim decision or escalation</li>")
        next_steps_html = "\n".join(next_steps[:3])
        
        critical_count = len([g for g in dossier.gaps if g.severity == 'High']) + len([c for c in dossier.conflicts if c.severity == 'High'])
        issues_line = f'<span style="font-size: 12px; color: #666;">Readiness {readiness.overall_score:.0f}/100 · {critical_count} critical · {dossier.appendix.get("total_documents", 0)} evidence items</span>' if readiness else ""
        issues_see = f'<p style="margin-top: 12px; font-size: 12px; color: #666;">See <strong>Issues</strong> tab for {len(high_priority_recs)} high-priority action(s).</p>' if high_priority_recs else ""
        
        return f"""
        <div id="tab-overview" class="cc-tab-content active">
            <div class="cc-panel" style="border-left: 4px solid #1e3a5f;">
                <div class="cc-panel-header" style="font-size: 15px;">Your next steps</div>
                <div class="cc-panel-body" style="padding: 14px 20px;">
                    <ul style="margin: 0; padding-left: 20px; font-size: 13px; line-height: 1.7; color: #333;">
                        {next_steps_html}
                    </ul>
                    <div style="margin-top: 10px;">{issues_line}</div>
                    {issues_see}
                </div>
            </div>
        </div>"""
    
    def _generate_similar_claims_html(self, dossier: ClaimDossier) -> str:
        """Generate Similar claims panel for Liability tab (compare with similar claims)."""
        similar = dossier.appendix.get("similar_claims") or []
        if not similar:
            return """
            <div class="cc-panel" style="margin-bottom: 16px; border-left: 4px solid #e9ecef;">
                <div class="cc-panel-header" style="background: #f8f9fa; color: #495057;">Similar claims</div>
                <div class="cc-panel-body" style="padding: 12px 16px;">
                    <p style="font-size: 13px; color: #666; margin: 0;">Similar claim comparison will appear here when claim history is connected.</p>
                </div>
            </div>"""
        lines = []
        for s in similar[:5]:
            count = s.get("count", 0)
            outcome = s.get("outcome", "—")
            reason = s.get("reason", "similar incident type")
            lines.append(f"<strong>{count}</strong> claims with {reason} were decided as <strong>{outcome}</strong>.")
        body = " ".join(lines) if lines else "No similar claims data."
        return f"""
            <div class="cc-panel" style="margin-bottom: 16px; border-left: 4px solid #1e3a5f;">
                <div class="cc-panel-header" style="background: #e7f3ff; color: #1e3a5f;">Similar claims</div>
                <div class="cc-panel-body" style="padding: 12px 16px;">
                    <p style="font-size: 13px; color: #333; margin: 0;">{body}</p>
                </div>
            </div>"""
    
    def _generate_liability_tab(self, dossier: ClaimDossier) -> str:
        """Generate liability assessment tab - prominently displayed for consultant."""
        if not dossier.liability_assessment:
            return """
        <div id="tab-liability" class="cc-tab-content">
            <div class="cc-panel">
                <div class="cc-panel-header">Preliminary Liability Assessment</div>
                <div class="cc-panel-body">
                    <p style="color: #666;">Preliminary liability assessment not available.</p>
                </div>
            </div>
        </div>"""
        
        assessment = dossier.liability_assessment
        confidence_class = assessment.confidence_level.lower()
        
        # Determine liability color
        liability_colors = {
            "Claimant at Fault": "#dc3545",
            "Third Party at Fault": "#28a745",
            "Shared Liability": "#ffc107",
            "Insufficient Information": "#6c757d",
            "No Fault / Single Vehicle": "#17a2b8"
        }
        liability_color = liability_colors.get(assessment.recommended_liability, "#1e3a5f")
        
        # First sentence of rationale for "in one sentence"
        rationale_first = (assessment.assessment_rationale or "").split(". ")[0]
        if rationale_first and not rationale_first.endswith("."):
            rationale_first += "."
        
        # Build factors list (for collapsible)
        factors_html = ""
        for factor in assessment.key_factors:
            factor_color = "#28a745" if factor.supports_party == assessment.recommended_liability else "#dc3545" if factor.supports_party != "Unclear" else "#6c757d"
            factors_html += f"""
            <div style="padding: 10px 12px; margin-bottom: 6px; background: #f8f9fa; border-left: 4px solid {factor_color}; border-radius: 2px; font-size: 12px;">
                <div style="font-weight: 600; color: #1e3a5f;">{factor.factor_type}</div>
                <div style="color: #666;">{factor.description}</div>
            </div>"""
        
        # Build supporting/contradicting evidence
        supporting_html = "".join([f'<li style="padding: 4px 0; color: #28a745;">✓ {ev}</li>' for ev in assessment.supporting_evidence[:8]])
        contradicting_html = "".join([f'<li style="padding: 4px 0; color: #dc3545;">⚠ {ev}</li>' for ev in assessment.contradicting_evidence[:8]])
        missing_html = "".join([f'<li style="padding: 4px 0; color: #ffc107;">? {info}</li>' for info in assessment.missing_information[:5]])
        
        # Liability percentage display
        percentage_html = ""
        if assessment.liability_percentage:
            if assessment.recommended_liability == "Shared Liability":
                claimant_pct = assessment.liability_percentage.get("Claimant", 0)
                third_party_pct = assessment.liability_percentage.get("Third Party", 0)
                percentage_html = f"""
                <div style="margin-top: 16px; padding: 16px; background: #fff3cd; border-radius: 4px;">
                    <div style="font-weight: 600; color: #856404; margin-bottom: 8px;">Liability Distribution</div>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">
                        <div>
                            <div style="font-size: 12px; color: #666; margin-bottom: 4px;">Claimant</div>
                            <div style="font-size: 24px; font-weight: 700; color: #dc3545;">{claimant_pct}%</div>
                        </div>
                        <div>
                            <div style="font-size: 12px; color: #666; margin-bottom: 4px;">Third Party</div>
                            <div style="font-size: 24px; font-weight: 700; color: #28a745;">{third_party_pct}%</div>
                        </div>
                    </div>
                </div>"""
        
        num_factors = len(assessment.key_factors)
        return f"""
        <div id="tab-liability" class="cc-tab-content">
            <!-- Verdict first (big, scannable) -->
            <div class="cc-panel" style="border-left: 6px solid {liability_color}; margin-bottom: 16px;">
                <div class="cc-panel-header" style="background: {'#d4edda' if assessment.recommended_liability == 'Third Party at Fault' else '#f8d7da' if assessment.recommended_liability == 'Claimant at Fault' else '#fff3cd' if assessment.recommended_liability == 'Shared Liability' else '#e9ecef'}; color: {'#155724' if assessment.recommended_liability == 'Third Party at Fault' else '#721c24' if assessment.recommended_liability == 'Claimant at Fault' else '#856404' if assessment.recommended_liability == 'Shared Liability' else '#495057'};">
                    <div style="display: flex; align-items: center; justify-content: space-between;">
                        <div>
                            <div style="font-size: 14px; font-weight: 600; margin-bottom: 2px; opacity: 0.9;">Preliminary liability</div>
                            <div style="font-size: 22px; font-weight: 700;">{assessment.recommended_liability}</div>
                        </div>
                        <div style="text-align: right;">
                            <div class="readiness-circle-small {confidence_class}" style="width: 56px; height: 56px; font-size: 20px;">{assessment.confidence_score:.0f}</div>
                            <div style="font-size: 11px; margin-top: 4px; text-transform: uppercase;">{assessment.confidence_level}</div>
                        </div>
                    </div>
                </div>
                <div class="cc-panel-body" style="padding: 12px 16px;">
                    <div style="font-size: 13px; color: #333; line-height: 1.5; margin-bottom: 12px;">{rationale_first}</div>
                    {percentage_html}
                    <div style="font-size: 11px; color: #856404; padding: 8px; background: #fffbf0; border-radius: 4px;">Preliminary only — not a final determination. Review evidence before deciding.</div>
                </div>
            </div>
            
            <!-- Similar claims (compare with similar claims) -->
            {self._generate_similar_claims_html(dossier)}
            
            <!-- Collapsible: Key factors -->
            <div class="cc-panel" style="margin-bottom: 12px;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="liability-factors">Key factors ({num_factors})</div>
                <div id="liability-factors" class="collapsible-body collapsed">{factors_html if factors_html else '<p style="color: #666; font-size: 12px;">No specific factors identified.</p>'}</div>
            </div>
            
            <!-- Collapsible: Evidence -->
            <div class="cc-panel" style="margin-bottom: 12px;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="liability-evidence">Supporting & contradicting evidence</div>
                <div id="liability-evidence" class="collapsible-body collapsed">
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
                        <div><div style="font-weight: 600; color: #155724; margin-bottom: 8px;">Supporting</div>{f'<ul style="list-style: none; padding: 0; margin: 0; font-size: 12px;">{supporting_html}</ul>' if supporting_html else '<p style="color: #666; font-size: 12px;">None identified.</p>'}</div>
                        <div><div style="font-weight: 600; color: #721c24; margin-bottom: 8px;">Contradicting</div>{f'<ul style="list-style: none; padding: 0; margin: 0; font-size: 12px;">{contradicting_html}</ul>' if contradicting_html else '<p style="color: #666; font-size: 12px;">None identified.</p>'}</div>
                    </div>
                </div>
            </div>
            
            {f'''<div class="cc-panel" style="margin-bottom: 12px; border-left: 4px solid #ffc107;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="liability-missing">Missing information ({len(assessment.missing_information)})</div>
                <div id="liability-missing" class="collapsible-body collapsed"><ul style="list-style: none; padding: 0; margin: 0; font-size: 12px;">{missing_html}</ul></div>
            </div>''' if missing_html else ''}
            
            <!-- Collapsible: Consultant guidance -->
            <div class="cc-panel" style="border-left: 4px solid #1e3a5f;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="liability-guidance">Consultant guidance</div>
                <div id="liability-guidance" class="collapsible-body collapsed"><div style="font-size: 12px; color: #333; line-height: 1.7; white-space: pre-line;">{assessment.consultant_guidance}</div></div>
            </div>
        </div>"""
    
    def _generate_issues_tab(self, dossier: ClaimDossier) -> str:
        """Single tab for gaps, conflicts, risks, and high-priority actions — one place to see what needs attention."""
        items = []
        for g in dossier.gaps:
            if g.severity == "High":
                items.append(("Gap", "High", g.gap_type, g.required_item))
        for c in dossier.conflicts:
            if c.severity == "High":
                items.append(("Conflict", "High", c.conflict_type, (c.description or "")[:120] + ("…" if len(c.description or "") > 120 else "")))
        for r in dossier.risks:
            if r.severity == "High":
                items.append(("Risk", "High", r.risk_type, (r.description or "")[:120] + ("…" if len(r.description or "") > 120 else "")))
        for rec in dossier.recommendations:
            if rec.priority == "High":
                items.append(("Action", "High", rec.action, ((rec.description or "")[:120] + ("…" if len(rec.description or "") > 120 else ""))))
        
        if not items:
            return """
        <div id="tab-issues" class="cc-tab-content">
            <div class="cc-panel">
                <div class="cc-panel-header">Issues & actions</div>
                <div class="cc-panel-body">
                    <p style="color: #28a745; font-weight: 500;">No critical issues. Claim is ready for assessment.</p>
                </div>
            </div>
        </div>"""
        
        rows = ""
        for kind, severity, title, detail in items[:20]:
            color = "#dc3545" if severity == "High" else "#ffc107"
            rows += f"""
            <tr>
                <td style="width: 80px;"><span style="font-size: 11px; font-weight: 600; color: {color};">{kind}</span></td>
                <td style="font-weight: 500;">{title}</td>
                <td style="font-size: 12px; color: #666;">{detail}</td>
            </tr>"""
        
        return f"""
        <div id="tab-issues" class="cc-tab-content">
            <div class="cc-panel">
                <div class="cc-panel-header">Issues & actions ({len(items)} items)</div>
                <div class="cc-panel-body" style="padding: 0;">
                    <table class="cc-table" style="margin: 0;">
                        <thead><tr><th>Type</th><th>Issue / action</th><th>Detail</th></tr></thead>
                        <tbody>{rows}</tbody>
                    </table>
                </div>
            </div>
        </div>"""
    
    def _generate_readiness_tab(self, dossier: ClaimDossier, fragment: bool = False) -> str:
        """Generate readiness index tab with scoring dashboard."""
        rows = ""
        for score in dossier.scoring_dashboard:
            score_class = "high" if score.overall_score >= 0.8 else "medium" if score.overall_score >= 0.6 else "low"
            rows += f"""
            <tr>
                <td><strong>{score.requirement_name}</strong><br><span style="color: #666; font-size: 11px;">{score.requirement_id}</span></td>
                <td>
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <span>{score.existence_score:.2f}</span>
                        <div class="score-bar" style="flex: 1;">
                            <div class="score-bar-fill {score_class}" style="width: {score.existence_score * 100}%"></div>
                        </div>
                    </div>
                </td>
                <td>
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <span>{score.completeness_score:.2f}</span>
                        <div class="score-bar" style="flex: 1;">
                            <div class="score-bar-fill {score_class}" style="width: {score.completeness_score * 100}%"></div>
                        </div>
                    </div>
                </td>
                <td>
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <span>{score.quality_score:.2f}</span>
                        <div class="score-bar" style="flex: 1;">
                            <div class="score-bar-fill {score_class}" style="width: {score.quality_score * 100}%"></div>
                        </div>
                    </div>
                </td>
                <td><strong>{score.overall_score:.2f}</strong></td>
                <td style="font-size: 11px; color: #666;">{score.rationale}</td>
            </tr>"""
        
        inner = f"""
            <div class="cc-panel">
                <div class="cc-panel-header">Scoring Dashboard</div>
                <div class="cc-panel-body">
                    <table class="cc-table">
                        <thead>
                            <tr>
                                <th>Requirement</th>
                                <th>Existence</th>
                                <th>Completeness</th>
                                <th>Quality</th>
                                <th>Overall</th>
                                <th>Rationale</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows}
                        </tbody>
                    </table>
                </div>
            </div>"""
        if fragment:
            return inner
        return f'<div id="tab-readiness" class="cc-tab-content">{inner}</div>'
    
    def _generate_facts_tab(self, dossier: ClaimDossier, fragment: bool = False) -> str:
        """Generate consolidated facts tab."""
        facts = dossier.consolidated_facts
        inner = f"""
            <div class="cc-panel">
                <div class="cc-panel-header">Incident Details</div>
                <div class="cc-panel-body">
                    <div class="facts-grid">
                        <div class="fact-card">
                            <div class="fact-label">Incident Date/Time</div>
                            <div class="fact-value">{facts.incident_datetime.strftime('%Y-%m-%d %H:%M') if facts.incident_datetime else 'Not available'}</div>
                        </div>
                        <div class="fact-card">
                            <div class="fact-label">Location</div>
                            <div class="fact-value">{facts.incident_location or 'Not available'}</div>
                        </div>
                        <div class="fact-card">
                            <div class="fact-label">Police Event Number</div>
                            <div class="fact-value">{facts.police_event_number or 'Not available'}</div>
                        </div>
                        <div class="fact-card">
                            <div class="fact-label">Policy Number</div>
                            <div class="fact-value">{facts.policy_number or 'Not available'}</div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">Claimants</div>
                <div class="cc-panel-body">
                    {'<ul style="list-style: none; padding: 0;">' + ''.join([f'<li style="padding: 8px; border-bottom: 1px solid #eee;">{c.value}</li>' for c in facts.claimants]) + '</ul>' if facts.claimants else '<p style="color: #666;">No claimants identified</p>'}
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">Vehicles</div>
                <div class="cc-panel-body">
                    {'<ul style="list-style: none; padding: 0;">' + ''.join([f'<li style="padding: 8px; border-bottom: 1px solid #eee;">{v.value}</li>' for v in facts.vehicles]) + '</ul>' if facts.vehicles else '<p style="color: #666;">No vehicles identified</p>'}
                </div>
            </div>
            
            <div class="cc-panel">
                <div class="cc-panel-header">Damage Areas</div>
                <div class="cc-panel-body">
                    {'<ul style="list-style: none; padding: 0;">' + ''.join([f'<li style="padding: 8px; border-bottom: 1px solid #eee;">{area}</li>' for area in facts.damage_areas]) + '</ul>' if facts.damage_areas else '<p style="color: #666;">No damage areas identified</p>'}
                </div>
            </div>"""
        if fragment:
            return inner
        return f'<div id="tab-facts" class="cc-tab-content">{inner}</div>'
    
    def _generate_timeline_tab(self, dossier: ClaimDossier, fragment: bool = False) -> str:
        """Generate timeline tab."""
        timeline_items = ""
        for event in dossier.master_timeline:
            timeline_items += f"""
            <div class="cc-timeline-item">
                <div class="cc-timeline-date">{event.timestamp.strftime('%Y-%m-%d %H:%M')}</div>
                <div class="cc-timeline-content">
                    <strong>{event.event_type}:</strong> {event.description}<br>
                    <span style="color: #999; font-size: 11px;">Source: {event.source_document}</span>
                </div>
            </div>"""
        inner = f"""
            <div class="cc-panel">
                <div class="cc-panel-header">Master Timeline</div>
                <div class="cc-panel-body">
                    <div class="cc-timeline">
                        {timeline_items if timeline_items else '<p style="color: #666;">No timeline events available</p>'}
                    </div>
                </div>
            </div>"""
        if fragment:
            return inner
        return f'<div id="tab-timeline" class="cc-tab-content">{inner}</div>'
    
    def _generate_gaps_tab(self, dossier: ClaimDossier, fragment: bool = False) -> str:
        """Generate gaps tab."""
        if not dossier.gaps:
            inner = """
            <div class="cc-panel">
                <div class="cc-panel-header">Gaps Identified</div>
                <div class="cc-panel-body">
                    <p style="color: #666;">No gaps identified.</p>
                </div>
            </div>"""
        else:
            gap_items = ""
            for gap in dossier.gaps:
                gap_items += f"""
            <div class="recommendation-item {gap.severity.lower()}">
                <div class="recommendation-header">
                    <div>
                        <div class="recommendation-title">{gap.gap_id} - {gap.gap_type}</div>
                        <div class="recommendation-description">{gap.description}</div>
                    </div>
                    <span class="cc-badge {gap.severity.lower()}">{gap.severity}</span>
                </div>
                <div style="font-size: 11px; color: #666; margin-top: 8px;">
                    <strong>Required Item:</strong> {gap.required_item}<br>
                    <strong>Confidence:</strong> {gap.confidence:.2f}<br>
                    <strong>Evidence References:</strong> {', '.join(gap.evidence_references[:3])}
                </div>
            </div>"""
            inner = f"""
            <div class="cc-panel">
                <div class="cc-panel-header">Gaps Identified ({len(dossier.gaps)})</div>
                <div class="cc-panel-body">
                    {gap_items}
                </div>
            </div>"""
        if fragment:
            return inner
        return f'<div id="tab-gaps" class="cc-tab-content">{inner}</div>'
    
    def _generate_conflicts_tab(self, dossier: ClaimDossier, fragment: bool = False) -> str:
        """Generate conflicts tab."""
        if not dossier.conflicts:
            inner = """
            <div class="cc-panel">
                <div class="cc-panel-header">Conflicts Detected</div>
                <div class="cc-panel-body">
                    <p style="color: #666;">No conflicts detected.</p>
                </div>
            </div>"""
        else:
            conflict_items = ""
            for conflict in dossier.conflicts:
                conflict_items += f"""
            <div class="recommendation-item {conflict.severity.lower()}">
                <div class="recommendation-header">
                    <div>
                        <div class="recommendation-title">{conflict.conflict_id} - {conflict.conflict_type}</div>
                        <div class="recommendation-description">{conflict.description}</div>
                    </div>
                    <span class="cc-badge {conflict.severity.lower()}">{conflict.severity}</span>
                </div>
                <div style="font-size: 11px; color: #666; margin-top: 8px;">
                    <strong>Conflicting Documents:</strong> {', '.join(conflict.conflicting_documents[:3])}<br>
                    <strong>Conflicting Values:</strong><br>
                    {'<br>'.join([f'&nbsp;&nbsp;• {doc_id}: {value}' for doc_id, value in list(conflict.conflicting_values.items())[:3]])}
                </div>
            </div>"""
            inner = f"""
            <div class="cc-panel">
                <div class="cc-panel-header">Conflicts Detected ({len(dossier.conflicts)})</div>
                <div class="cc-panel-body">
                    {conflict_items}
                </div>
            </div>"""
        if fragment:
            return inner
        return f'<div id="tab-conflicts" class="cc-tab-content">{inner}</div>'
    
    def _generate_risks_tab(self, dossier: ClaimDossier, fragment: bool = False) -> str:
        """Generate risks tab."""
        if not dossier.risks:
            inner = """
            <div class="cc-panel">
                <div class="cc-panel-header">Risks Flagged</div>
                <div class="cc-panel-body">
                    <p style="color: #666;">No risks flagged.</p>
                </div>
            </div>"""
        else:
            risk_items = ""
            for risk in dossier.risks:
                risk_items += f"""
            <div class="recommendation-item {risk.severity.lower()}">
                <div class="recommendation-header">
                    <div>
                        <div class="recommendation-title">{risk.risk_id} - {risk.risk_type}</div>
                        <div class="recommendation-description">{risk.description}</div>
                    </div>
                    <span class="cc-badge {risk.severity.lower()}">{risk.severity}</span>
                </div>
                <div style="font-size: 11px; color: #666; margin-top: 8px;">
                    <strong>Indicators:</strong> {', '.join(risk.indicators)}<br>
                    <strong>Confidence:</strong> {risk.confidence:.2f}<br>
                    <strong>Evidence References:</strong> {', '.join(risk.evidence_references[:3])}
                </div>
            </div>"""
            inner = f"""
            <div class="cc-panel">
                <div class="cc-panel-header">Risks Flagged ({len(dossier.risks)})</div>
                <div class="cc-panel-body">
                    {risk_items}
                </div>
            </div>"""
        if fragment:
            return inner
        return f'<div id="tab-risks" class="cc-tab-content">{inner}</div>'
    
    def _get_recommendation_because(self, rec: Recommendation, dossier: ClaimDossier) -> str:
        """Build 'Because: [GAP-001] ...; [CONF-002] ...' from related gaps, conflicts, risks."""
        lookup_gap: Dict[str, str] = {g.gap_id: f"{g.gap_type}: {g.required_item}" for g in dossier.gaps}
        lookup_conflict: Dict[str, str] = {c.conflict_id: f"{c.conflict_type}: {(c.description or '')[:60]}" for c in dossier.conflicts}
        lookup_risk: Dict[str, str] = {r.risk_id: f"{r.risk_type}: {(r.description or '')[:60]}" for r in dossier.risks}
        parts: List[str] = []
        for gid in rec.related_gaps:
            if gid in lookup_gap:
                parts.append(f"[{gid}] {lookup_gap[gid]}")
        for cid in rec.related_conflicts:
            if cid in lookup_conflict:
                parts.append(f"[{cid}] {lookup_conflict[cid]}")
        for rid in rec.related_risks:
            if rid in lookup_risk:
                parts.append(f"[{rid}] {lookup_risk[rid]}")
        if not parts:
            return ""
        return "Because: " + "; ".join(parts)
    
    def _recommendation_copy_html(self, rec: Recommendation) -> str:
        """Hidden textareas and one-click copy buttons for a recommendation."""
        notes_text = f"{rec.action}\n\n{rec.description}"
        outreach_escaped = html.escape(rec.templated_outreach or "") if rec.templated_outreach else ""
        notes_escaped = html.escape(notes_text)
        sid = rec.recommendation_id.replace(".", "-")
        html_parts = [
            f'<textarea id="copy-{sid}-notes" class="copy-target" readonly>{notes_escaped}</textarea>',
        ]
        if rec.templated_outreach:
            html_parts.append(f'<textarea id="copy-{sid}-outreach" class="copy-target" readonly>{outreach_escaped}</textarea>')
        html_parts.append('<div class="one-click-actions">')
        html_parts.append(f'<button type="button" class="btn-copy" onclick="copyFromId(\'copy-{sid}-notes\'); showCopyToast();">Copy to notes</button>')
        if rec.templated_outreach:
            html_parts.append(f'<button type="button" class="btn-copy" onclick="copyFromId(\'copy-{sid}-outreach\'); showCopyToast();">Copy outreach</button>')
        html_parts.append('</div>')
        return "\n".join(html_parts)
    
    def _generate_recommendations_tab(self, dossier: ClaimDossier, fragment: bool = False) -> str:
        """Generate consultant-focused recommendations tab with actionable steps."""
        if not dossier.recommendations:
            inner = """
            <div class="cc-panel" style="border-left: 4px solid #28a745;">
                <div class="cc-panel-header" style="background: #d4edda; color: #155724;">
                    <strong>✓ No Immediate Actions Required</strong>
                </div>
                <div class="cc-panel-body">
                    <p style="color: #666; text-align: center; padding: 20px;">Claim documentation is complete. You may proceed with preliminary liability assessment.</p>
                </div>
            </div>"""
            if fragment:
                return inner
            return f'<div id="tab-recommendations" class="cc-tab-content">{inner}</div>'
        
        # Group by priority
        high_priority = [r for r in dossier.recommendations if r.priority == 'High']
        medium_priority = [r for r in dossier.recommendations if r.priority == 'Medium']
        low_priority = [r for r in dossier.recommendations if r.priority == 'Low']
        
        def generate_action_steps(rec):
            """Generate actionable steps for a recommendation."""
            steps = []
            
            # Extract action steps from description
            if "Request" in rec.action or "Obtain" in rec.action:
                steps.append(f"Identify the appropriate contact person for {rec.action.lower()}")
                steps.append(f"Prepare communication using the templated outreach below")
                steps.append(f"Send request and set follow-up reminder for 3 business days")
                steps.append(f"Update claim notes with action taken")
            elif "Resolve" in rec.action or "Investigate" in rec.action:
                steps.append(f"Review conflicting documents or evidence")
                steps.append(f"Identify the source of the discrepancy")
                steps.append(f"Contact relevant parties to clarify information")
                steps.append(f"Document resolution in claim file")
            elif "Review" in rec.action:
                steps.append(f"Access relevant documents in claim file")
                steps.append(f"Conduct thorough review of {rec.action.lower().replace('review ', '')}")
                steps.append(f"Document findings and decision rationale")
                steps.append(f"Update claim status accordingly")
            else:
                steps.append(f"Review the recommendation details below")
                steps.append(f"Determine appropriate action based on claim circumstances")
                steps.append(f"Execute action and document in claim notes")
            
            return steps
        
        rec_items = ""
        
        # High Priority Section
        if high_priority:
            rec_items += f"""
            <div class="cc-panel" style="border-left: 4px solid #dc3545; margin-bottom: 20px;">
                <div class="cc-panel-header" style="background: #f8d7da; color: #721c24;">
                    <strong>🔴 High Priority Actions ({len(high_priority)})</strong>
                    <span style="font-size: 12px; font-weight: normal;">Address these before proceeding with assessment</span>
                </div>
                <div class="cc-panel-body">"""
            
            for rec in high_priority:
                steps = generate_action_steps(rec)
                because_line = self._get_recommendation_because(rec, dossier)
                copy_html = self._recommendation_copy_html(rec)
                rec_items += f"""
                <div class="recommendation-item high" style="margin-bottom: 20px;">
                    <div class="recommendation-header">
                        <div style="flex: 1;">
                            <div class="recommendation-title">{rec.action}</div>
                            <div class="recommendation-description">{rec.description}</div>
                            {f'<div style="font-size: 12px; color: #1e3a5f; margin-top: 8px;"><strong>Why this recommendation?</strong> {html.escape(because_line)}</div>' if because_line else ''}
                            <div style="font-size: 11px; color: #666; margin-top: 8px;">
                                <strong>Why this matters:</strong> {rec.rationale}
                            </div>
                        </div>
                        <span class="cc-badge high">HIGH</span>
                    </div>
                    
                    <div class="recommendation-action-box">
                        <h4>Action Steps</h4>
                        <ol class="recommendation-steps" style="list-style: decimal; padding-left: 20px;">
                            {''.join([f'<li>{step}</li>' for step in steps])}
                        </ol>
                    </div>
                    
                    {f'''<div class="recommendation-outreach" style="margin-top: 12px;">
                        <strong style="display: block; margin-bottom: 8px; color: #1e3a5f;">Suggested Outreach Template:</strong>
                        <div style="background: white; padding: 12px; border-radius: 4px; font-family: 'Courier New', monospace; font-size: 11px; white-space: pre-wrap; border: 1px solid #ddd;">{rec.templated_outreach}</div>
                    </div>''' if rec.templated_outreach else ''}
                    {copy_html}
                </div>"""
            
            rec_items += "</div></div>"
        
        # Medium Priority Section
        if medium_priority:
            rec_items += f"""
            <div class="cc-panel" style="border-left: 4px solid #ffc107; margin-bottom: 20px;">
                <div class="cc-panel-header" style="background: #fff3cd; color: #856404;">
                    <strong>🟡 Medium Priority Actions ({len(medium_priority)})</strong>
                    <span style="font-size: 12px; font-weight: normal;">Address when convenient, but before final assessment</span>
                </div>
                <div class="cc-panel-body">"""
            
            for rec in medium_priority:
                steps = generate_action_steps(rec)
                because_line = self._get_recommendation_because(rec, dossier)
                copy_html = self._recommendation_copy_html(rec)
                rec_items += f"""
                <div class="recommendation-item medium" style="margin-bottom: 16px;">
                    <div class="recommendation-header">
                        <div style="flex: 1;">
                            <div class="recommendation-title">{rec.action}</div>
                            <div class="recommendation-description">{rec.description}</div>
                            {f'<div style="font-size: 12px; color: #1e3a5f; margin-top: 6px;"><strong>Why this recommendation?</strong> {html.escape(because_line)}</div>' if because_line else ''}
                        </div>
                        <span class="cc-badge medium">MEDIUM</span>
                    </div>
                    <div style="margin-top: 8px; padding-left: 16px;">
                        <ul style="list-style: none; padding: 0;">
                            {''.join([f'<li style="padding: 4px 0; font-size: 11px; color: #666;">→ {step}</li>' for step in steps[:3]])}
                        </ul>
                    </div>
                    {copy_html}
                </div>"""
            
            rec_items += "</div></div>"
        
        # Low Priority Section (collapsed by default)
        if low_priority:
            rec_items += f"""
            <div class="cc-panel" style="border-left: 4px solid #6c757d;">
                <div class="cc-panel-header" style="background: #e9ecef; color: #495057; cursor: pointer;" onclick="this.nextElementSibling.style.display = this.nextElementSibling.style.display === 'none' ? 'block' : 'none';">
                    <strong>⚪ Low Priority Items ({len(low_priority)})</strong>
                    <span style="font-size: 12px; font-weight: normal;">Click to expand</span>
                </div>
                <div class="cc-panel-body" style="display: none;">
                    {''.join([f'''
                    <div class="recommendation-item low" style="margin-bottom: 12px;">
                        <div class="recommendation-header">
                            <div style="flex: 1;">
                                <div class="recommendation-title">{rec.action}</div>
                                <div class="recommendation-description" style="font-size: 11px;">{rec.description}</div>
                            </div>
                            <span class="cc-badge low">LOW</span>
                        </div>
                    </div>''' for rec in low_priority])}
                </div>
            </div>"""
        
        inner = f"""
            <div style="margin-bottom: 16px; padding: 12px; background: #e7f3ff; border-left: 4px solid #1e3a5f; border-radius: 4px;">
                <strong style="color: #1e3a5f;">Consultant Guidance:</strong>
                <span style="color: #666; font-size: 12px;">This section provides prioritized, actionable steps to move the claim forward. Focus on High Priority items first, then Medium Priority as time permits.</span>
            </div>
            {rec_items}"""
        if fragment:
            return inner
        return f'<div id="tab-recommendations" class="cc-tab-content">{inner}</div>'
    
    def _generate_detail_tab(self, dossier: ClaimDossier) -> str:
        """Detail tab with collapsible sections (Readiness, Facts, Timeline, Gaps, Conflicts, Risks). Recommendations has its own tab."""
        r = self._generate_readiness_tab(dossier, fragment=True)
        f = self._generate_facts_tab(dossier, fragment=True)
        t = self._generate_timeline_tab(dossier, fragment=True)
        g = self._generate_gaps_tab(dossier, fragment=True)
        c = self._generate_conflicts_tab(dossier, fragment=True)
        rk = self._generate_risks_tab(dossier, fragment=True)
        return f"""
        <div id="tab-detail" class="cc-tab-content">
            <div class="cc-panel" style="margin-bottom: 12px;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="detail-readiness">Readiness</div>
                <div id="detail-readiness" class="collapsible-body collapsed">{r}</div>
            </div>
            <div class="cc-panel" style="margin-bottom: 12px;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="detail-facts">Facts</div>
                <div id="detail-facts" class="collapsible-body collapsed">{f}</div>
            </div>
            <div class="cc-panel" style="margin-bottom: 12px;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="detail-timeline">Timeline</div>
                <div id="detail-timeline" class="collapsible-body collapsed">{t}</div>
            </div>
            <div class="cc-panel" style="margin-bottom: 12px;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="detail-gaps">Gaps</div>
                <div id="detail-gaps" class="collapsible-body collapsed">{g}</div>
            </div>
            <div class="cc-panel" style="margin-bottom: 12px;">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="detail-conflicts">Conflicts</div>
                <div id="detail-conflicts" class="collapsible-body collapsed">{c}</div>
            </div>
            <div class="cc-panel">
                <div class="collapsible-header collapsed" onclick="toggleCollapse(this)" data-target="detail-risks">Risks</div>
                <div id="detail-risks" class="collapsible-body collapsed">{rk}</div>
            </div>
        </div>"""
    
    def _generate_evidence_tab(self, dossier: ClaimDossier) -> str:
        """Generate Evidence tab (documents reworded as Evidence)."""
        doc_rows = ""
        for doc_id, summary in dossier.document_summaries.items():
            doc_rows += f"""
            <tr>
                <td><strong>{doc_id}</strong></td>
                <td>{summary[:200]}{'...' if len(summary) > 200 else ''}</td>
            </tr>"""
        
        return f"""
        <div id="tab-evidence" class="cc-tab-content">
            <div class="cc-panel">
                <div class="cc-panel-header">Evidence</div>
                <div class="cc-panel-body">
                    <table class="cc-table">
                        <thead>
                            <tr>
                                <th>Evidence ID</th>
                                <th>Summary</th>
                            </tr>
                        </thead>
                        <tbody>
                            {doc_rows if doc_rows else '<tr><td colspan="2" style="text-align: center; color: #666;">No evidence available</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>"""
    
    def _get_javascript(self) -> str:
        """Get JavaScript for tab switching and collapsibles."""
        return """
    <script>
        function showTab(tabId) {
            document.querySelectorAll('.cc-tab-content').forEach(tab => tab.classList.remove('active'));
            document.querySelectorAll('.cc-tab').forEach(btn => btn.classList.remove('active'));
            var content = document.getElementById('tab-' + tabId);
            if (content) content.classList.add('active');
            var btn = document.querySelector('.cc-tab[data-tab="' + tabId + '"]');
            if (btn) btn.classList.add('active');
        }
        function toggleCollapse(headerEl) {
            var targetId = headerEl.getAttribute('data-target');
            var body = document.getElementById(targetId);
            if (!body) return;
            var isCollapsed = body.classList.contains('collapsed');
            body.classList.toggle('collapsed', !isCollapsed);
            headerEl.classList.toggle('collapsed', isCollapsed);
        }
        function copyFromId(id) {
            var el = document.getElementById(id);
            if (!el) return;
            el.select();
            el.setSelectionRange(0, 99999);
            try { document.execCommand('copy'); } catch (e) { navigator.clipboard && navigator.clipboard.writeText(el.value); }
        }
        function showCopyToast() {
            var t = document.getElementById('copy-toast');
            if (!t) return;
            t.classList.remove('show');
            t.offsetHeight;
            t.classList.add('show');
            setTimeout(function() { t.classList.remove('show'); }, 2500);
        }
    </script>"""
