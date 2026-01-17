"""PDF renderer using ReportLab"""

from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.lib import colors
from app.renderers.base import ResumeRenderer
from app.models.resume import ResumeData
from app.models.template import TemplateConfig


class PDFRenderer(ResumeRenderer):
    """PDF resume renderer using ReportLab (ATS-safe)"""
    
    def get_output_extension(self) -> str:
        return ".pdf"
    
    def render(self, resume_data: ResumeData, template: TemplateConfig, output_path: Path) -> Path:
        """Render resume as PDF"""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )
        
        story = []
        styles = self._create_styles(template)
        
        # Company branding header - centered company name and department
        branding = template.branding
        header_table = Table([
            [
                Paragraph(f"<b>{branding.company_name}</b>", styles['company_header']),
                Paragraph(branding.template_label, styles['template_label'])
            ],
            [Paragraph(branding.department_name, styles['department_header']), ""]
        ], colWidths=[4.5*inch, 2*inch])
        header_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, 1), 'CENTER'),
            ('ALIGN', (1, 0), (1, 1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Candidate name
        if resume_data.contact.name:
            story.append(Paragraph(resume_data.contact.name.upper(), styles['name']))
            story.append(Spacer(1, 0.1*inch))
        
        # Contact line - Phone | Email | Location
        contact_parts = []
        if resume_data.contact.phone:
            contact_parts.append(resume_data.contact.phone)
        if resume_data.contact.email:
            contact_parts.append(resume_data.contact.email)
        if resume_data.contact.location:
            contact_parts.append(resume_data.contact.location)
        if contact_parts:
            story.append(Paragraph(" | ".join(contact_parts), styles['contact']))
            story.append(Spacer(1, 0.2*inch))
        
        # Sections in template order
        section_order = template.get_section_order()
        for section_id in section_order:
            section = resume_data.get_section(section_id)
            if section and section.content.strip():
                # Section header
                section_label = template.get_section_label(section_id)
                story.append(Paragraph(section_label, styles['section_header']))
                story.append(Spacer(1, 0.1*inch))
                
                # Handle skills section differently - comma-separated on one line
                if section_id == "skills":
                    # Skills should be rendered as comma-separated list on one line
                    skills_text = section.content.strip()
                    # Remove bullets and convert to comma-separated
                    skills_list = [s.strip().replace('•', '').strip() for s in skills_text.split('\n') if s.strip()]
                    skills_text = ", ".join(skills_list)
                    story.append(Paragraph(skills_text, styles['body']))
                else:
                    # Regular section content with bullets
                    content_lines = section.content.split('\n')
                    for line in content_lines:
                        if line.strip():
                            # Replace bullets with HTML bullet
                            line_html = line.replace('•', '&bull;')
                            story.append(Paragraph(line_html, styles['body']))
                            story.append(Spacer(1, 0.05*inch))
                
                story.append(Spacer(1, 0.15*inch))
        
        doc.build(story)
        return output_path
    
    def _create_styles(self, template: TemplateConfig):
        """Create paragraph styles from template config"""
        styles = getSampleStyleSheet()
        
        typo = template.typography
        
        # Custom styles
        styles.add(ParagraphStyle(
            name='company_header',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            alignment=TA_CENTER,
            spaceAfter=4
        ))
        
        styles.add(ParagraphStyle(
            name='department_header',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            alignment=TA_CENTER
        ))
        
        styles.add(ParagraphStyle(
            name='template_label',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            alignment=TA_RIGHT,
            textColor=colors.grey
        ))
        
        styles.add(ParagraphStyle(
            name='name',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=typo.name_font_size_pt,
            alignment=TA_LEFT,
            spaceAfter=6
        ))
        
        styles.add(ParagraphStyle(
            name='contact',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=typo.base_font_size_pt,
            alignment=TA_LEFT
        ))
        
        styles.add(ParagraphStyle(
            name='section_header',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=typo.section_header_font_size_pt,
            alignment=TA_LEFT,
            spaceAfter=6
        ))
        
        styles.add(ParagraphStyle(
            name='body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=typo.base_font_size_pt,
            alignment=TA_LEFT,
            leading=typo.base_font_size_pt * typo.line_height
        ))
        
        return styles

