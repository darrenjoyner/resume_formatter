# Recruiter Formatter

A B2B tool for converting resumes into a standardized, company-approved format with batch processing capabilities.

## Features

- **Locked Template System**: Company-approved resume format with ATS-safe rendering
- **Batch Processing**: Process up to 50 resumes at once with performance limits
- **Multiple Input Formats**: PDF and DOCX support
- **Multiple Output Formats**: PDF, DOCX, and TXT export
- **Edge Case Handling**: Robust parsing for multi-column layouts, scanned PDFs, table-based layouts
- **Security & Compliance**: Auto-delete, minimal data retention, GDPR-aligned
- **Performance Monitoring**: Observability metrics and logging

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your settings

# Run the application
# Note: If you have DEBUG environment variable set, unset it first:
# unset DEBUG
python3 -m uvicorn app.main:app --reload

# Run tests
pytest tests/
```

## Project Structure

```
api/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration management
│   ├── models/              # Pydantic models
│   ├── parsers/             # Resume parsing (PDF/DOCX)
│   ├── normalizers/         # Content normalization
│   ├── renderers/           # Output rendering (PDF/DOCX/TXT)
│   ├── batch/               # Batch processing logic
│   ├── security/            # Security & compliance
│   └── templates/           # Template configuration
├── tests/                   # Test suite
├── storage/                 # Storage directory (created automatically)
├── temp/                    # Temporary files (created automatically)
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variables template
└── README.md               # This file
```

## Configuration

See `app/config.py` for configuration options including:

- Batch limits (file count, size limits)
- Timeouts and performance caps
- Security settings (retention periods, access control)
- Template configuration

## License

Proprietary - Internal B2B Tool
