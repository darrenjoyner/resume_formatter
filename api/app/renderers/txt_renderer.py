"""Plain text renderer"""

from pathlib import Path
from app.renderers.base import ResumeRenderer
from app.models.resume import ResumeData
from app.models.template import TemplateConfig


class TXTRenderer(ResumeRenderer):
    """Plain text resume renderer (ATS-safe, simple format)"""
    
    def get_output_extension(self) -> str:
        return ".txt"
    
    def render(self, resume_data: ResumeData, template: TemplateConfig, output_path: Path) -> Path:
        """Render resume as plain text"""
        lines = []
        branding = template.branding
        
        # Company branding header
        lines.append(f"{branding.company_name:^70} {branding.template_label:>30}")
        lines.append(f"{branding.department_name:^70}")
        lines.append("")
        
        # Candidate name
        if resume_data.contact.name:
            lines.append(resume_data.contact.name.upper())
            lines.append("")
        
        # Contact line - Phone | Email | Location
        contact_parts = []
        if resume_data.contact.phone:
            contact_parts.append(resume_data.contact.phone)
        if resume_data.contact.email:
            contact_parts.append(resume_data.contact.email)
        if resume_data.contact.location:
            contact_parts.append(resume_data.contact.location)
        if contact_parts:
            lines.append(" | ".join(contact_parts))
            lines.append("")
        
        # Sections in template order
        section_order = template.get_section_order()
        for section_id in section_order:
            section = resume_data.get_section(section_id)
            if section and section.content.strip():
                # Section header
                section_label = template.get_section_label(section_id)
                lines.append(section_label)
                lines.append("=" * len(section_label))
                lines.append("")
                
                # Handle skills section differently - comma-separated on one line
                if section_id == "skills":
                    skills_text = section.content.strip()
                    skills_list = [s.strip().replace('•', '').strip() for s in skills_text.split('\n') if s.strip()]
                    skills_text = ", ".join(skills_list)
                    lines.append(skills_text)
                else:
                    # Regular section content
                    content_lines = section.content.split('\n')
                    for line in content_lines:
                        if line.strip():
                            lines.append(line)
                lines.append("")
        
        # Write to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        
        return output_path

