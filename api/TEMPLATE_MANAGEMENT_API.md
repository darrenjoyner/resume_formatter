# Template Management API Documentation

The template management API allows users to upload, delete, list, and manage resume templates. Templates are stored locally in `storage/templates/` directory.

## Endpoints

### List All Templates

**GET** `/api/v1/templates`

Returns a list of all available templates and the currently active template ID.

**Response:**
```json
{
  "templates": [
    {
      "template_id": "default",
      "name": "Company Standard Resume Format",
      "created_at": "2026-01-14T...",
      "updated_at": "2026-01-14T...",
      "is_default": true,
      "locked": true
    },
    {
      "template_id": "custom-template-uuid",
      "name": "Custom Template",
      "created_at": "2026-01-14T...",
      "updated_at": "2026-01-14T...",
      "is_default": false,
      "locked": false
    }
  ],
  "active_template_id": "default"
}
```

### Get Specific Template

**GET** `/api/v1/templates/{template_id}`

Returns the full template configuration for a specific template.

**Parameters:**
- `template_id` (path): The ID of the template to retrieve

**Response:**
```json
{
  "schema_version": "1.0.0",
  "template_id": "default",
  "name": "Company Standard Resume Format",
  "locked": true,
  "ats_mode": true,
  "typography": {
    "font_family": "Calibri",
    "base_font_size_pt": 11,
    "name_font_size_pt": 14,
    "section_header_font_size_pt": 12,
    "line_height": 1.15
  },
  "branding": {
    "company_name": "WREN LIVESEY",
    "department_name": "TALENT ACQUISITION",
    "template_label": "Resume Template"
  },
  "sections": [...]
}
```

### Get Active Template

**GET** `/api/v1/templates/active`

Returns the currently active template configuration.

**Response:** Same format as Get Specific Template

### Set Active Template

**POST** `/api/v1/templates/active`

Sets which template should be used for processing batches.

**Request Body:**
```json
{
  "template_id": "custom-template-uuid"
}
```

**Response:**
```json
{
  "template_id": "custom-template-uuid",
  "message": "Active template updated"
}
```

### Upload Template from File

**POST** `/api/v1/templates/upload`

Uploads a template from a file (DOCX, PDF, DOTX, TXT, or JSON). The file is automatically converted to JSON format for storage, and the original file is preserved.

**Supported File Types:**
- `.docx` - Word document template
- `.dotx` - Word template file
- `.pdf` - PDF template
- `.txt` - Plain text template
- `.json` - JSON template configuration (legacy support)

**Request:**
- `file` (multipart/form-data): Template file in any supported format
- `name` (optional, form data): Custom name for the template

**Response:**
```json
{
  "template_id": "uploaded-template-uuid",
  "message": "Template uploaded and converted successfully",
  "file_type": ".docx",
  "template": { /* full template config */ }
}
```

**Example using curl:**
```bash
# Upload DOCX template
curl -X POST "http://localhost:8000/api/v1/templates/upload" \
  -F "file=@my_template.docx" \
  -F "name=My Custom Template"

# Upload PDF template
curl -X POST "http://localhost:8000/api/v1/templates/upload" \
  -F "file=@company_template.pdf" \
  -F "name=Company Template"
```

**Note:** The system automatically extracts:
- Company name and branding from headers
- Typography settings (fonts, sizes)
- Section structure
- The original file is stored for frontend display

### Download Original Template File

**GET** `/api/v1/templates/{template_id}/original`

Downloads the original template file as it was uploaded (DOCX, PDF, TXT, etc.).

**Parameters:**
- `template_id` (path): The ID of the template

**Response:** File download (original file format)

**Example:**
```bash
curl -O "http://localhost:8000/api/v1/templates/{template_id}/original"
```

### Delete Template

**DELETE** `/api/v1/templates/{template_id}`

Deletes a template and its original file. Cannot delete the default template.

**Parameters:**
- `template_id` (path): The ID of the template to delete

**Response:**
```json
{
  "template_id": "deleted-template-uuid",
  "message": "Template deleted successfully"
}
```

**Error Responses:**
- `400`: Cannot delete default template
- `404`: Template not found

## Using Templates in Batch Processing

When uploading a batch, you can optionally specify which template to use:

**POST** `/api/v1/batch/upload`

**Query Parameters:**
- `template_id` (optional): Template ID to use. If not provided, uses the active template.

**Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/batch/upload?template_id=custom-uuid&output_format=pdf" \
  -F "files=@resume1.pdf" \
  -F "files=@resume2.pdf"
```

## Template Storage

Templates are stored locally in JSON format, with original files preserved:
```
storage/templates/
  - default.json          # Default template (cannot be deleted)
  - {template_id}.json    # Custom templates (JSON format)
  - originals/
    - {template_id}_template.docx  # Original uploaded files
    - {template_id}_template.pdf
```

The active template is tracked in:
```
storage/active_template.json
```

**Important:** The frontend can display the original template file by downloading it from `/api/v1/templates/{template_id}/original`. The JSON format is used internally for processing.

## Frontend Integration Examples

### React/JavaScript Example

```javascript
// List all templates
const response = await fetch('http://localhost:8000/api/v1/templates');
const data = await response.json();
console.log('Templates:', data.templates);
console.log('Active:', data.active_template_id);

// Set active template
await fetch('http://localhost:8000/api/v1/templates/active', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ template_id: 'custom-uuid' })
});

// Upload template (DOCX, PDF, TXT, etc.)
const formData = new FormData();
formData.append('file', fileInput.files[0]); // Can be .docx, .pdf, .txt, .dotx
formData.append('name', 'My Template');
const uploadResponse = await fetch('http://localhost:8000/api/v1/templates/upload', {
  method: 'POST',
  body: formData
});
const uploadData = await uploadResponse.json();
console.log('Uploaded template:', uploadData.template_id);

// Download original template file for display
const originalUrl = `http://localhost:8000/api/v1/templates/${uploadData.template_id}/original`;
// Use this URL to display the original template in the frontend

// Delete template
await fetch(`http://localhost:8000/api/v1/templates/${templateId}`, {
  method: 'DELETE'
});

// Process batch with specific template
const batchFormData = new FormData();
files.forEach(file => batchFormData.append('files', file));
await fetch(`http://localhost:8000/api/v1/batch/upload?template_id=${templateId}&output_format=pdf`, {
  method: 'POST',
  body: batchFormData
});
```

## Notes

- The `default` template cannot be deleted or overwritten
- Templates are stored as JSON files for easy backup and migration
- The active template setting persists across server restarts
- All template operations are logged in the audit system

