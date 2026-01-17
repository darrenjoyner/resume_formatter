"""Text normalization (whitespace, encoding, hyphenation)"""

import re
import unicodedata


class TextNormalizer:
    """Normalize text content (whitespace, encoding issues, hyphenation)"""
    
    def normalize(self, text: str) -> str:
        """Normalize text content"""
        normalized = text
        
        # Fix encoding issues
        normalized = self._fix_encoding(normalized)
        
        # Fix hyphenation (remove soft hyphens, fix broken words)
        normalized = self._fix_hyphenation(normalized)
        
        # Normalize whitespace
        normalized = self._normalize_whitespace(normalized)
        
        # Remove headers/footers artifacts (repeated text)
        normalized = self._remove_header_footer_artifacts(normalized)
        
        return normalized
    
    def _fix_encoding(self, text: str) -> str:
        """Fix common encoding issues"""
        # Replace common encoding artifacts
        replacements = {
            '\u2013': '-',  # En dash
            '\u2014': '--',  # Em dash
            '\u2018': "'",  # Left single quote
            '\u2019': "'",  # Right single quote
            '\u201c': '"',  # Left double quote
            '\u201d': '"',  # Right double quote
            '\u2026': '...',  # Ellipsis
            '\u00a0': ' ',  # Non-breaking space
            '\ufeff': '',  # BOM
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        # Normalize unicode (NFKC normalization)
        try:
            text = unicodedata.normalize('NFKC', text)
        except Exception:
            pass  # Keep original if normalization fails
        
        return text
    
    def _fix_hyphenation(self, text: str) -> str:
        """Fix hyphenation issues (broken words across lines)"""
        # Remove soft hyphens
        text = text.replace('\u00ad', '')
        
        # Fix words broken across lines (word-\nword -> word)
        # Pattern: word ending with hyphen, newline, continuation
        text = re.sub(r'(\w+)-\s*\n\s*(\w+)', r'\1\2', text)
        
        return text
    
    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace"""
        # Replace tabs with spaces
        text = text.replace('\t', ' ')
        
        # Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        
        # Normalize line breaks (preserve intentional breaks)
        # Replace multiple newlines with double newline (paragraph break)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remove trailing whitespace from lines
        lines = text.split('\n')
        lines = [line.rstrip() for line in lines]
        text = '\n'.join(lines)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def _remove_header_footer_artifacts(self, text: str) -> str:
        """Remove repeated header/footer text"""
        lines = text.split('\n')
        if len(lines) < 3:
            return text
        
        # Simple heuristic: if first and last line are identical and short, likely header/footer
        if lines[0].strip() == lines[-1].strip() and len(lines[0].strip()) < 50:
            # Check if it appears multiple times
            count = sum(1 for line in lines if line.strip() == lines[0].strip())
            if count > len(lines) * 0.3:  # Appears in >30% of lines
                # Remove all instances
                lines = [line for line in lines if line.strip() != lines[0].strip()]
                return '\n'.join(lines)
        
        return text

