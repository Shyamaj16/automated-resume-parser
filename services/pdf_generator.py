import io
import json
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def generate_candidate_pdf(candidate):
    """
    Generates a structured PDF report for a candidate's parsed details.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=40, leftMargin=40,
                            topMargin=40, bottomMargin=40)
    story = []
    styles = getSampleStyleSheet()

    # Custom Styles for Premium Look
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor("#1A365D"),
        spaceAfter=15
    )
    
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor("#2B6CB0"),
        spaceBefore=15,
        spaceAfter=6,
    )
    
    body_style = styles['Normal']
    bold_style = ParagraphStyle('BoldStyle', parent=styles['Normal'], fontName='Helvetica-Bold')

    # Candidate Name Header
    story.append(Paragraph(candidate.name, title_style))
    story.append(Spacer(1, 5))
    
    # Contact Info Block
    contact_info = []
    if candidate.email:
        contact_info.append(Paragraph(f"<b>Email:</b> {candidate.email}", body_style))
    if candidate.phone:
        contact_info.append(Paragraph(f"<b>Phone:</b> {candidate.phone}", body_style))
    if candidate.address:
        contact_info.append(Paragraph(f"<b>Address:</b> {candidate.address}", body_style))
    if candidate.linkedin:
        contact_info.append(Paragraph(f"<b>LinkedIn:</b> <font color='blue'>{candidate.linkedin}</font>", body_style))
    if candidate.github:
        contact_info.append(Paragraph(f"<b>GitHub:</b> <font color='blue'>{candidate.github}</font>", body_style))

    contact_data = [[item] for item in contact_info]
    if contact_data:
        t = Table(contact_data, colWidths=[500])
        t.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F7FAFC")),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
            ('LEFTPADDING', (0,0), (-1,-1), 10),
            ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

    # Experience Details
    story.append(Paragraph("Professional Summary", section_heading))
    story.append(Paragraph(f"<b>Total Work Experience:</b> {candidate.experience_years} Years", body_style))
    story.append(Spacer(1, 10))

    # Skills List
    story.append(Paragraph("Technical Skills", section_heading))
    skills_list = [s.skill_name for s in candidate.skills]
    if skills_list:
        story.append(Paragraph(", ".join(skills_list), body_style))
    else:
        story.append(Paragraph("No technical skills registered.", body_style))
    story.append(Spacer(1, 10))

    # Education Block
    story.append(Paragraph("Education History", section_heading))
    if candidate.education:
        try:
            edu = json.loads(candidate.education)
            edu_data = [
                [Paragraph("<b>Degree:</b>", bold_style), Paragraph(edu.get('degree', 'N/A'), body_style)],
                [Paragraph("<b>Institution:</b>", bold_style), Paragraph(edu.get('school', 'N/A'), body_style)],
                [Paragraph("<b>Graduation:</b>", bold_style), Paragraph(edu.get('graduation_year', 'N/A'), body_style)],
                [Paragraph("<b>GPA/CGPA:</b>", bold_style), Paragraph(edu.get('gpa', 'N/A'), body_style)]
            ]
            edu_table = Table(edu_data, colWidths=[100, 400])
            edu_table.setStyle(TableStyle([
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 3),
                ('TOPPADDING', (0,0), (-1,-1), 3),
            ]))
            story.append(edu_table)
        except Exception:
            story.append(Paragraph(candidate.education, body_style))
    else:
        story.append(Paragraph("No education records found.", body_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
