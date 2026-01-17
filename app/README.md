# Resume Formatter Desktop App

A PyQt6 desktop application client for the Recruiter Formatter API.

## About

This is a standalone desktop application that connects to the Recruiter Formatter backend API.

## Features

- Upload multiple resume files (PDF, DOCX)
- Select output format (PDF, DOCX, TXT)
- View batch processing status
- Download formatted resumes as ZIP
- Simple, intuitive GUI

## Requirements

- Python 3.9+
- Backend API running (default: http://localhost:8000)

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

## Configuration

Create a `.env` file (optional):

```env
API_BASE_URL=http://localhost:8000
```

Or the app will use `http://localhost:8000` by default.

## Running the App

```bash
python main.py
```

## Usage

1. Click "Select Files" to choose resume files
2. Select output format (PDF, DOCX, or TXT)
3. Click "Upload and Process" to start batch processing
4. Wait for processing to complete
5. Click "Download ZIP" to download the formatted resumes

## Testing

Before running the GUI, you can test the interface components:

```bash
python test_interface.py
```

This will:

- Test imports
- Check API connection
- Verify GUI components (if PyQt6 is installed)

## Project Structure

```
app/
├── main.py              # Main application entry point
├── app.py               # PyQt6 GUI application
├── api_client.py        # API client for backend communication
├── test_interface.py    # Test script for interface components
├── example_resumes/     # Example resume files for testing
├── requirements.txt     # Python dependencies
├── .env.example        # Environment variables template
└── README.md           # This file
```

## Notes

- The desktop app will automatically attempt to start the backend API if it's not running
- The backend API should be located in the sibling `api/` directory
- All paths are relative to the project root, making the application portable
