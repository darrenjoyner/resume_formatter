# Resume Formatter

A desktop application for formatting resumes with a standardized template. The application consists of a PyQt6 frontend (`app`) and a FastAPI backend (`api`).

## Project Structure

```
Resume formatter/
├── api/                    # Backend API (FastAPI)
│   ├── app/               # Application code
│   ├── tests/             # Test suite
│   ├── requirements.txt   # Python dependencies
│   └── README.md          # API documentation
├── app/                    # Frontend Desktop App (PyQt6)
│   ├── app.py             # Main application
│   ├── api_client.py      # API client
│   ├── main.py            # Entry point
│   ├── requirements.txt   # Python dependencies
│   └── README.md          # App documentation
└── README.md              # This file
```

## Features

- **Template Management**: Upload, select, and manage resume templates
- **Batch Processing**: Process multiple resumes at once (up to 50 files)
- **Multiple Formats**: Support for PDF, DOCX, and TXT input/output
- **Locked Templates**: Secure template system with lock/unlock functionality
- **Portable**: All paths are relative, can be moved to any location

## Quick Start

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

### Installation

1. **Clone or download the repository**

2. **Set up the Backend API:**

   ```bash
   cd api
   pip install -r requirements.txt
   
   # Copy and configure environment variables (optional)
   cp .env.example .env
   # Edit .env if needed
   ```

3. **Set up the Frontend App:**

   ```bash
   cd ../app
   pip install -r requirements.txt
   
   # Copy and configure environment variables (optional)
   cp .env.example .env
   # Edit .env if needed
   ```

### Running the Application

1. **Start the Backend API** (in one terminal):

   ```bash
   cd api
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

   The API will be available at `http://localhost:8000`

2. **Start the Frontend App** (in another terminal):

   ```bash
   cd app
   python main.py
   ```

   **Note:** The desktop app will automatically try to start the backend server if it's not running. You can also start them manually as shown above.

### Alternative: Let the App Start the Backend

The desktop app can automatically start the backend server. Just run:

```bash
cd app
python main.py
```

The app will detect if the backend is running, and if not, it will attempt to start it automatically.

## Configuration

### Backend (api/)

Configuration is managed through environment variables. See `api/.env.example` for available options.

Key settings:
- `API_BASE_URL`: Backend API URL (default: `http://localhost:8000`)
- `STORAGE_PATH`: Path for storing files (default: `./storage`)
- `DATA_RETENTION_HOURS`: Hours before auto-deletion (default: `24`)

### Frontend (app/)

Configuration is managed through environment variables. See `app/.env.example` for available options.

Key settings:
- `API_BASE_URL`: Backend API URL (default: `http://localhost:8000`)

## Usage

1. **Start both backend and frontend** (see Quick Start above)

2. **In the Desktop App:**
   - Select files (Single or Multiple mode)
   - Choose output format (PDF, DOCX, or TXT)
   - Upload and process resumes
   - Download formatted resumes as ZIP

3. **Template Management:**
   - Upload templates (DOCX, PDF, DOTX, TXT, or JSON)
   - Select active template
   - Lock/unlock templates
   - Download original template files

## Testing

### Test Backend

```bash
cd api
pytest tests/
```

### Test Frontend Connection

The desktop app will automatically check the API connection on startup. You can also test manually:

```bash
cd app
python test_interface.py
```

## Development

### Project Layout

- **Backend (`api/`)**: FastAPI application with batch processing, template management, and security features
- **Frontend (`app/`)**: PyQt6 desktop application with GUI for file upload, template management, and results download

### Portability

The application is designed to be portable:

- All paths are relative to the project root
- No hardcoded absolute paths (except for fallback detection)
- Environment variables for configuration
- Storage directories are created automatically

## Troubleshooting

### Backend not starting

- Check if port 8000 is already in use
- Verify Python version (3.9+)
- Ensure all dependencies are installed: `pip install -r requirements.txt`

### Frontend can't connect to backend

- Verify backend is running: Visit `http://localhost:8000/health`
- Check `API_BASE_URL` in `app/.env`
- Check firewall settings

### File upload issues

- Verify file sizes are within limits (20MB per file, 200MB per batch)
- Check supported formats: PDF, DOCX, DOC, TXT
- Ensure sufficient disk space in storage directory

## License

Proprietary - Internal Tool

## Support

For issues or questions, please refer to the individual README files:
- Backend: `api/README.md`
- Frontend: `app/README.md`

