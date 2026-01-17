"""Bullet point normalization"""

import re
from typing import List


class BulletNormalizer:
    """Normalize bullet points and list formatting"""
    
    # Common bullet characters that need normalization
    BULLET_CHARS = [
        '•', '·', '◦', '▪', '▫', '‣', '⁃', '⁌', '⁍',
        '→', '►', '▪', '▸', '▹', '▪', '▫',
        '○', '●', '◘', '◙', '◦', '•',
        '\u2022', '\u2023', '\u2043', '\u204c', '\u204d',  # Unicode bullets
        '\u2219', '\u22c5', '\u00b7', '\u00d7',
    ]
    
    # Bullet artifacts that appear in PDFs
    BULLET_ARTIFACTS = [
        'ﬁ', 'ﬂ',  # Ligatures that can look like bullets
    ]
    
    STANDARD_BULLET = '•'
    
    def normalize(self, text: str) -> str:
        """Normalize bullet points in text"""
        normalized = text
        
        # Replace all bullet characters with standard bullet
        for bullet in self.BULLET_CHARS + self.BULLET_ARTIFACTS:
            normalized = normalized.replace(bullet, self.STANDARD_BULLET)
        
        # Normalize hyphen bullets (when used as bullets, not in dates)
        # Pattern: line starting with hyphen, dash, or en-dash followed by space
        normalized = re.sub(r'^[\s]*[-–—]\s+', self.STANDARD_BULLET + ' ', normalized, flags=re.MULTILINE)
        
        # Fix wrapped bullets (bullet on one line, text on next)
        normalized = re.sub(
            r'(\n\s*)' + re.escape(self.STANDARD_BULLET) + r'\s*\n\s*',
            r'\1' + self.STANDARD_BULLET + ' ',
            normalized
        )
        
        # Ensure single space after bullet
        normalized = re.sub(
            re.escape(self.STANDARD_BULLET) + r'\s+',
            self.STANDARD_BULLET + ' ',
            normalized
        )
        
        return normalized
    
    def extract_bullet_items(self, text: str) -> List[str]:
        """Extract individual bullet items from text"""
        lines = text.split('\n')
        items = []
        current_item = []
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_item:
                    items.append(' '.join(current_item))
                    current_item = []
                continue
            
            # Check if line starts with bullet
            if line.startswith(self.STANDARD_BULLET):
                if current_item:
                    items.append(' '.join(current_item))
                current_item = [line[1:].strip()]
            else:
                if current_item:
                    current_item.append(line)
                else:
                    # Line without bullet, treat as standalone
                    items.append(line)
        
        if current_item:
            items.append(' '.join(current_item))
        
        return [item for item in items if item.strip()]

