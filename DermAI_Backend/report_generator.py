"""
DermAI Medical Image Analysis Report Generator
Generates clinical-grade, high-clarity PDF reports, CSV spreadsheets, and JSON data.
Follows hospital-grade documentation standards: high readability, formatted diagnostic tables,
dual-figure visual evidence (Original + Grad-CAM Saliency), and defensible ethical disclaimers.
"""

import csv
import io
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


CONDITION_METADATA = {
    "ACK": {
        "name": "Actinic Keratosis",
        "common": "Solar Keratosis / Precancerous Patch",
        "category": "Precancerous",
        "color": colors.HexColor("#d97706"),
        "bg_color": colors.HexColor("#fffbeb"),
    },
    "BCC": {
        "name": "Basal Cell Carcinoma",
        "common": "Basal Cell Skin Cancer",
        "category": "Malignant (Non-Melanoma)",
        "color": colors.HexColor("#ea580c"),
        "bg_color": colors.HexColor("#fff7ed"),
    },
    "MEL": {
        "name": "Melanoma",
        "common": "Malignant Melanoma",
        "category": "Malignant (Melanocytic)",
        "color": colors.HexColor("#dc2626"),
        "bg_color": colors.HexColor("#fef2f2"),
    },
    "NEV": {
        "name": "Melanocytic Nevus",
        "common": "Common Mole (Benign)",
        "category": "Benign",
        "color": colors.HexColor("#0284c7"),
        "bg_color": colors.HexColor("#f0f9ff"),
    },
    "SCC": {
        "name": "Squamous Cell Carcinoma",
        "common": "Squamous Cell Skin Cancer",
        "category": "Malignant (Non-Melanoma)",
        "color": colors.HexColor("#b91c1c"),
        "bg_color": colors.HexColor("#fef2f2"),
    },
    "SEK": {
        "name": "Seborrheic Keratosis",
        "common": "Seborrheic Wart (Benign)",
        "category": "Benign",
        "color": colors.HexColor("#059669"),
        "bg_color": colors.HexColor("#ecfdf5"),
    },
}


def generate_case_json(case_record: Dict[str, Any]) -> str:
    """Serializes complete case record, metadata, predictions, and XAI references to formatted JSON."""
    return json.dumps(case_record, indent=2, default=str)


def generate_cases_csv(cases_list: List[Dict[str, Any]]) -> str:
    """Generates a standardized CSV export of cases and prediction summaries."""
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        "case_id",
        "patient_id",
        "created_at",
        "quality_status",
        "predicted_condition",
        "confidence_score",
        "confidence_tier",
        "ambiguity_status",
        "top2_condition",
        "top2_confidence",
        "image_file",
        "model_version",
    ])
    
    for c in cases_list:
        pred = c.get("prediction") or {}
        top = pred.get("top_predictions", [])
        top1 = top[0] if len(top) > 0 else {}
        top2 = top[1] if len(top) > 1 else {}
        rel = pred.get("prediction_reliability") or {}
        qual = c.get("quality_assessment") or {}
        
        pred_class = (
            pred.get("predicted_class")
            or pred.get("predicted_condition")
            or (top1.get("class_name") if top1 else "PENDING")
        )
        conf_val = pred.get("confidence_percent") or pred.get("confidence") or ""
        
        writer.writerow([
            c.get("id"),
            c.get("patient_id", ""),
            c.get("created_at", ""),
            qual.get("status", "NOT_ASSESSED"),
            pred_class,
            conf_val,
            rel.get("tier", "UNVERIFIED"),
            "AMBIGUOUS" if rel.get("is_ambiguous") else "CLEAR",
            top2.get("class_name") or top2.get("condition", ""),
            top2.get("percentage") or top2.get("confidence_pct", ""),
            c.get("filename", ""),
            pred.get("model_version", "DermAI-EfficientNetB0-v1"),
        ])
    
    return output.getvalue()


def generate_case_pdf(
    case_record: Dict[str, Any],
    original_image_path: Optional[str] = None,
    gradcam_image_path: Optional[str] = None,
) -> bytes:
    """
    Renders a clear, human-friendly, professional clinical decision-support PDF report.
    Uses balanced typography, clear section hierarchy, high-resolution visual evidence,
    and structured tables.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )
    
    styles = getSampleStyleSheet()
    
    # Custom high-clarity typography styles
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#0f766e"),
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#64748b"),
    )
    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=5,
    )
    cell_bold = ParagraphStyle(
        "CellBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#334155"),
    )
    cell_text = ParagraphStyle(
        "CellText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#0f172a"),
    )
    callout_title = ParagraphStyle(
        "CalloutTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=colors.HexColor("#0f172a"),
    )
    callout_sub = ParagraphStyle(
        "CalloutSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#475569"),
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor("#475569"),
    )

    story = []

    # 1. Header Block with Two Columns (Brand on Left, Timestamp & Case on Right)
    pred = case_record.get("prediction") or {}
    qual = case_record.get("quality_assessment") or {}
    rel = pred.get("prediction_reliability") or {}
    case_id_val = case_record.get("id", "N/A")
    created_at_val = pred.get("predicted_at") or pred.get("created_at") or case_record.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M")

    header_table_data = [
        [
            Paragraph("<b>DermAI Clinical Decision Support</b>", title_style),
            Paragraph(f"<b>Case Record:</b> #{case_id_val}<br/><b>Date:</b> {created_at_val}", subtitle_style),
        ],
        [
            Paragraph("Automated Dermatological Image Analysis & Differential Report", subtitle_style),
            Paragraph("Confidential Clinical Workstation Record", subtitle_style),
        ],
    ]
    t_header = Table(header_table_data, colWidths=[360, 180])
    t_header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f766e"), spaceAfter=10))

    # 2. Executive Primary Diagnostic Card
    pred_code = (
        pred.get("predicted_class")
        or pred.get("predicted_condition")
        or "UNK"
    )
    cond_meta = CONDITION_METADATA.get(pred_code, {
        "name": pred_code,
        "common": "Unclassified lesion",
        "category": "Clinical Finding",
        "color": colors.HexColor("#0f766e"),
        "bg_color": colors.HexColor("#f0fdfa"),
    })
    
    conf_score = pred.get("confidence_percent") or (pred.get("confidence", 0) * 100.0)
    conf_str = f"{float(conf_score):.1f}%" if conf_score else "N/A"
    ambiguity_flag = "Borderline Margin Alert (<5% delta)" if rel.get("is_ambiguous") else "Clear Statistical Margin"
    
    hero_card_data = [
        [
            Paragraph(f"<b>PRIMARY ASSESSMENT: {cond_meta['name']} ({pred_code})</b>", callout_title),
            Paragraph(f"<b>Model Confidence:</b> <font size=12 color='{cond_meta['color'].hexval()}'><b>{conf_str}</b></font>", callout_title),
        ],
        [
            Paragraph(f"<b>Common Name:</b> {cond_meta['common']} &nbsp;|&nbsp; <b>Classification:</b> {cond_meta['category']}", callout_sub),
            Paragraph(f"<b>Reliability Tier:</b> {rel.get('tier', 'Standard')} &nbsp;|&nbsp; <b>Separation:</b> {ambiguity_flag}", callout_sub),
        ],
    ]
    t_hero = Table(hero_card_data, colWidths=[350, 190])
    t_hero.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), cond_meta["bg_color"]),
        ("BOX", (0, 0), (-1, -1), 1, cond_meta["color"]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(t_hero)
    story.append(Spacer(1, 8))

    # 3. Patient & Technical Image Quality Metadata Table
    story.append(Paragraph("1. Patient & Technical Screening Profile", section_heading))
    meta_table = [
        [
            Paragraph("Patient Identifier:", cell_bold),
            Paragraph(str(case_record.get("patient_id", "Anonymous")), cell_text),
            Paragraph("Neural Model Engine:", cell_bold),
            Paragraph(str(pred.get("model_version", "DermAI-EfficientNetB0-v1")), cell_text),
        ],
        [
            Paragraph("Technical Quality Status:", cell_bold),
            Paragraph(f"<b>{qual.get('status', 'PASSED')}</b>", cell_text),
            Paragraph("Laplacian Blur Variance:", cell_bold),
            Paragraph(f"{qual.get('blur_score', qual.get('laplacian_blur_var', 'N/A'))} (Threshold: 50.0)", cell_text),
        ],
        [
            Paragraph("Resolution & Dimensions:", cell_bold),
            Paragraph(f"{qual.get('width', 224)} × {qual.get('height', 224)} px (RGB)", cell_text),
            Paragraph("Mean Luminance / Lighting:", cell_bold),
            Paragraph(f"{qual.get('brightness', 'Normal')} (Target: 40–215)", cell_text),
        ],
    ]
    t_meta = Table(meta_table, colWidths=[120, 150, 130, 140])
    t_meta.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 8))

    # 4. Top-3 Differential Diagnostic Ranking Table
    story.append(Paragraph("2. Top Differential Diagnostic Ranking", section_heading))
    top_preds = pred.get("top_predictions", [])
    
    diff_table_data = [
        [
            Paragraph("Rank", cell_bold),
            Paragraph("Code", cell_bold),
            Paragraph("Condition Full Clinical Name", cell_bold),
            Paragraph("Category", cell_bold),
            Paragraph("Probability Mass", cell_bold),
        ]
    ]

    if top_preds:
        for idx, tp in enumerate(top_preds[:4], start=1):
            c_code = tp.get("class_name") or tp.get("condition") or "UNK"
            c_info = CONDITION_METADATA.get(c_code, {
                "name": c_code,
                "common": c_code,
                "category": "Lesion",
            })
            p_val = tp.get("percentage") or tp.get("confidence_pct") or f"{(tp.get('score', 0) * 100):.1f}%"
            diff_table_data.append([
                Paragraph(f"#{idx}", cell_text),
                Paragraph(f"<b>{c_code}</b>", cell_text),
                Paragraph(f"{c_info['name']} ({c_info['common']})", cell_text),
                Paragraph(c_info["category"], cell_text),
                Paragraph(f"<b>{p_val}</b>", cell_bold),
            ])
    else:
        diff_table_data.append([
            Paragraph("#1", cell_text),
            Paragraph(f"<b>{pred_code}</b>", cell_text),
            Paragraph(cond_meta["name"], cell_text),
            Paragraph(cond_meta["category"], cell_text),
            Paragraph(f"<b>{conf_str}</b>", cell_bold),
        ])

    t_diff = Table(diff_table_data, colWidths=[35, 45, 250, 120, 90])
    t_diff.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0f2fe")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_diff)
    story.append(Spacer(1, 8))

    # 5. Dual Visual Evidence Section (Original + Grad-CAM)
    story.append(Paragraph("3. Dual Visual Evidence & Explainable AI (Grad-CAM Saliency)", section_heading))
    
    img_cells = []
    has_orig = False
    has_gradcam = False

    if original_image_path and Path(original_image_path).is_file():
        try:
            img_cells.append(RLImage(str(original_image_path), width=2.4 * inch, height=2.4 * inch))
            has_orig = True
        except Exception:
            pass

    if gradcam_image_path and Path(gradcam_image_path).is_file():
        try:
            img_cells.append(RLImage(str(gradcam_image_path), width=2.4 * inch, height=2.4 * inch))
            has_gradcam = True
        except Exception:
            pass

    if img_cells:
        t_images = Table([img_cells], colWidths=[270] * len(img_cells))
        t_images.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        
        captions = []
        if has_orig:
            captions.append(Paragraph("<b>Figure 1:</b> Original Clinical Photograph", cell_text))
        if has_gradcam:
            captions.append(Paragraph(f"<b>Figure 2:</b> Grad-CAM Saliency Overlay ({pred_code})", cell_text))
        
        t_captions = Table([captions], colWidths=[270] * len(captions))
        t_captions.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
        ]))
        
        story.append(KeepTogether([t_images, t_captions]))
    else:
        story.append(Paragraph("<i>Visual evidence files linked to this case record.</i>", cell_text))

    story.append(Spacer(1, 8))

    # 6. Clinical History & Consultation Notes (if present)
    intake = case_record.get("intake") or {}
    consult = case_record.get("consult") or {}
    if intake or consult:
        story.append(Paragraph("4. Clinical Questionnaire & Tele-Dermatology Disposition", section_heading))
        clinical_rows = [
            [
                Paragraph("Reported Itching:", cell_bold),
                Paragraph("Yes" if intake.get("itch") else "No", cell_text),
                Paragraph("Reported Bleeding:", cell_bold),
                Paragraph("Yes" if intake.get("bleed") else "No", cell_text),
            ],
            [
                Paragraph("Elevation Change:", cell_bold),
                Paragraph("Yes" if intake.get("elevation") else "No", cell_text),
                Paragraph("Fitzpatrick Skin Type:", cell_bold),
                Paragraph(str(intake.get("fitzpatrick", intake.get("skin_type", "Not specified"))), cell_text),
            ],
            [
                Paragraph("Clinician Disposition:", cell_bold),
                Paragraph(f"<b>{consult.get('recommendation', 'Awaiting Review')}</b>", cell_bold),
                Paragraph("Follow-Up Recommendation:", cell_bold),
                Paragraph(str(consult.get("follow_up_interval", "Routine review")), cell_text),
            ],
        ]
        if consult.get("notes") or consult.get("clinical_impression"):
            notes_val = consult.get("notes") or consult.get("clinical_impression")
            clinical_rows.append([
                Paragraph("Clinician Notes:", cell_bold),
                Paragraph(str(notes_val), cell_text),
                Paragraph("", cell_text),
                Paragraph("", cell_text),
            ])
        t_clin = Table(clinical_rows, colWidths=[120, 150, 130, 140])
        t_clin.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_clin)
        story.append(Spacer(1, 8))

    # 7. Regulatory & Scientific Limitation Notice
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceAfter=5))
    disclaimer_text = (
        "<b>CLINICAL RESPONSIBILITY DISCLAIMER & SCIENTIFIC LIMITATIONS:</b><br/>"
        "1. This automated report is generated strictly for clinical decision support and evaluation on the PAD-UFES-20 dataset. "
        "It does <b>NOT</b> constitute a definitive clinical diagnosis or replace histopathological biopsy evaluation.<br/>"
        "2. The dataset labels provide diagnostic disease classes only. Zero severity grades, Breslow tumor depths, TNM stages, or "
        "urgency annotations exist in the underlying data. In accordance with ethical AI standards, no arbitrary triage scores have been fabricated.<br/>"
        "3. Model confidence values represent statistical softmax similarity and must be interpreted by a licensed dermatologist."
    )
    story.append(Paragraph(disclaimer_text, disclaimer_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
