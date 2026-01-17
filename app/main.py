#!/usr/bin/env python3
"""Main entry point for Recruiter Formatter Desktop App"""

import sys
from pathlib import Path

# Add parent directory to path if needed (for imports)
sys.path.insert(0, str(Path(__file__).parent))

from app import ResumeFormatterApp
from PyQt6.QtWidgets import QApplication

def main():
    """Application entry point"""
    app = QApplication(sys.argv)
    app.setApplicationName("Recruiter Formatter")
    
    window = ResumeFormatterApp()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

