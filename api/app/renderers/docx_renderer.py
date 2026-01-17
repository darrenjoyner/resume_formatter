"""DOCX renderer using python-docx"""

from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from app.renderers.base import ResumeRenderer
from app.models.resume import ResumeData
from app.models.template import TemplateConfig


class DOCXRenderer(ResumeRenderer):
    """DOCX resume renderer using python-docx (ATS-safe)"""
    
    def get_output_extension(self) -> str:
        return ".docx"
    
    def render(self, resume_data: ResumeData, template: TemplateConfig, output_path: Path) -> Path:
        """Render resume as DOCX"""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        doc = Document()
        
        # Set margins (0.75 inch = 54 points)
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(0.75)
            section.bottom_margin = Inches(0.75)
            section.left_margin = Inches(0.75)
            section.right_margin = Inches(0.75)
        
        typo = template.typography
        branding = template.branding
        
        # Company branding header - using table for layout with centered company info
        # Create a 2-column table for header layout
        table = doc.add_table(rows=2, cols=2)
        table.columns[0].width = Inches(4.5)
        table.columns[1].width = Inches(2.0)
        
        # Row 1: Company name (centered across both columns) with template label on right
        # We'll put company name in left cell centered, template label in right cell
        company_cell = table.rows[0].cells[0]
        company_p = company_cell.paragraphs[0]
        company_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        company_run = company_p.add_run(branding.company_name)
        company_run.font.name = typo.font_family
        company_run.font.bold = True
        company_run.font.size = Pt(12)
        
        template_cell = table.rows[0].cells[1]
        template_p = template_cell.paragraphs[0]
        template_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        template_run = template_p.add_run(branding.template_label)
        template_run.font.name = typo.font_family
        template_run.font.size = Pt(9)
        
        # Row 2: Department name (centered in left column)
        dept_cell = table.rows[1].cells[0]
        dept_p = dept_cell.paragraphs[0]
        dept_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        dept_run = dept_p.add_run(branding.department_name)
        dept_run.font.name = typo.font_family
        dept_run.font.size = Pt(10)
        
        # Remove table borders for clean look
        tbl = table._tbl
        tblBorders = OxmlElement('w:tblBorders')
        for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            border = OxmlElement(f'w:{border_name}')
            border.set(qn('w:val'), 'nil')
            tblBorders.append(border)
        tbl.tblPr.append(tblBorders)
        
        doc.add_paragraph()  # Blank line
        
        # Candidate name
        if resume_data.contact.name:
            p = doc.add_paragraph(resume_data.contact.name.upper())
            p.runs[0].font.name = typo.font_family
            p.runs[0].font.bold = True
            p.runs[0].font.size = Pt(typo.name_font_size_pt)
            doc.add_paragraph()
        
        # Contact line - Phone | Email | Location
        contact_parts = []
        if resume_data.contact.phone:
            contact_parts.append(resume_data.contact.phone)
        if resume_data.contact.email:
            contact_parts.append(resume_data.contact.email)
        if resume_data.contact.location:
            contact_parts.append(resume_data.contact.location)
        if contact_parts:
            p = doc.add_paragraph(" | ".join(contact_parts))
            p.runs[0].font.name = typo.font_family
            p.runs[0].font.size = Pt(typo.base_font_size_pt)
            doc.add_paragraph()
        
        # Sections in template order
        section_order = template.get_section_order()
        for section_id in section_order:
            section = resume_data.get_section(section_id)
            if section and section.content.strip():
                # Section header
                section_label = template.get_section_label(section_id)
                p = doc.add_paragraph(section_label)
                p.runs[0].font.name = typo.font_family
                p.runs[0].font.bold = True
                p.runs[0].font.size = Pt(typo.section_header_font_size_pt)
                doc.add_paragraph()
                
                # Handle skills section differently - comma-separated on one line
                if section_id == "skills":
                    # Skills should be rendered as comma-separated list on one line
                    skills_text = section.content.strip()
                    # Remove bullets and convert to comma-separated
                    skills_list = [s.strip().replace('•', '').strip() for s in skills_text.split('\n') if s.strip()]
                    skills_text = ", ".join(skills_list)
                    p = doc.add_paragraph(skills_text)
                    p.runs[0].font.name = typo.font_family
                    p.runs[0].font.size = Pt(typo.base_font_size_pt)
                else:
                    # Regular section content
                    content_lines = section.content.split('\n')
                    for line in content_lines:
                        if line.strip():
                            p = doc.add_paragraph(line)
                            p.runs[0].font.name = typo.font_family
                            p.runs[0].font.size = Pt(typo.base_font_size_pt)
                            p.paragraph_format.line_spacing = typo.line_height
        
        doc.save(str(output_path))
        return output_path

