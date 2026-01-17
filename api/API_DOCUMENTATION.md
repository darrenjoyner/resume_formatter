# Frontend API Integration Guide

## Base Configuration

**Base URL**: `http://localhost:8000` (development) or your production URL

**API Version**: v1

**Content Type**:

- JSON: `application/json`
- File Uploads: `multipart/form-data`

---

## Authentication

The API uses Bearer token authentication. However, **authentication is currently simplified** for demo purposes.

### Headers Required

```
Authorization: Bearer <token>
X-User-ID: <user_id>  (optional, for audit logging)
```

**Note**: In the current implementation, authentication validation is simplified. For production, you'll need to:

1. Implement a login endpoint to get JWT tokens
2. Store tokens securely (localStorage, cookies, etc.)
3. Include tokens in all authenticated requests

---

## API Endpoints

### 1. Health Check

**GET** `/health`

Check if the API is running.

**Response:**

```json
{
  "status": "healthy"
}
```

**Example (JavaScript):**

```javascript
const response = await fetch("http://localhost:8000/health");
const data = await response.json();
console.log(data.status); // "healthy"
```

---

### 2. Get Root Info

**GET** `/`

Get API information.

**Response:**

```json
{
  "name": "Recruiter Formatter",
  "version": "1.0.0",
  "status": "running"
}
```

---

### 3. Upload and Process Batch

**POST** `/api/v1/batch/upload`

Upload multiple resume files and process them into the standardized format.

**Request:**

- **Method**: POST
- **Content-Type**: `multipart/form-data`
- **Query Parameters**:
  - `output_format` (optional, default: "pdf"): Output format - one of: "pdf", "docx", "txt"
  - `template_id` (optional): Template ID to use for formatting. If not provided, uses the active template.
- **Body**: FormData with files
- **Headers**:
  - `X-User-ID` (optional): User identifier for audit logging

**Request Format:**

```javascript
const formData = new FormData();
formData.append("files", file1);
formData.append("files", file2);
// ... add more files

const response = await fetch(
  "http://localhost:8000/api/v1/batch/upload?output_format=pdf&template_id=custom-template-uuid",
  {
    method: "POST",
    headers: {
      "X-User-ID": "user123", // optional
    },
    body: formData,
  }
);
```

**Response (Success - 200):**

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "total_files": 2,
  "successful_files": 2,
  "failed_files": 0,
  "files": [
    {
      "file_id": "660e8400-e29b-41d4-a716-446655440001",
      "filename": "/path/to/resume1.pdf",
      "status": "success",
      "error": null,
      "quality_flags": []
    },
    {
      "file_id": "770e8400-e29b-41d4-a716-446655440002",
      "filename": "/path/to/resume2.docx",
      "status": "success",
      "error": null,
      "quality_flags": ["multi_column_detected"]
    }
  ]
}
```

**Status Values:**

- `pending` - Job is queued
- `processing` - Currently processing
- `completed` - All files processed successfully
- `partial_success` - Some files succeeded, some failed
- `failed` - All files failed

**File Status Values:**

- `pending` - Not yet processed
- `processing` - Currently being processed
- `success` - Successfully processed
- `failed` - Processing failed
- `skipped` - File was skipped

**Quality Flags:**
Possible values: `multi_column_detected`, `scanned_pdf`, `table_layout`, `missing_sections`, `date_format_issues`, `encoding_issues`, `large_file`, `many_pages`

**Error Response (400):**

```json
{
  "detail": {
    "errors": [
      "Batch size 51 exceeds maximum of 50 files",
      "File large_resume.pdf size 25.5 MB exceeds maximum of 20 MB"
    ]
  }
}
```

**Validation Limits:**

- Max files per batch: 50
- Max batch size: 200 MB
- Max single file size: 20 MB
- Supported file types: PDF (.pdf), DOCX (.docx, .doc)

**Example (React):**

```jsx
const handleFileUpload = async (files) => {
  const formData = new FormData();
  Array.from(files).forEach((file) => {
    formData.append("files", file);
  });

  try {
    const response = await fetch(
      `http://localhost:8000/api/v1/batch/upload?output_format=pdf`,
      {
        method: "POST",
        headers: {
          "X-User-ID": getCurrentUserId(),
        },
        body: formData,
      }
    );

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail?.errors?.join(", ") || "Upload failed");
    }

    const result = await response.json();
    console.log("Job ID:", result.job_id);
    console.log("Status:", result.status);

    // Store job_id to download later
    localStorage.setItem("currentJobId", result.job_id);

    return result;
  } catch (error) {
    console.error("Upload error:", error);
    throw error;
  }
};
```

---

### 4. Download Batch Output

**GET** `/api/v1/batch/{job_id}/download`

Download the ZIP file containing all formatted resumes from a batch job.

**Request:**

- **Method**: GET
- **Path Parameter**: `job_id` - The job ID returned from upload
- **Headers**:
  - `X-User-ID` (optional): User identifier

**Example:**

```javascript
const jobId = "550e8400-e29b-41d4-a716-446655440000";
const response = await fetch(
  `http://localhost:8000/api/v1/batch/${jobId}/download`,
  {
    method: "GET",
    headers: {
      "X-User-ID": "user123",
    },
  }
);

if (response.ok) {
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `resumes_${jobId}.zip`;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
}
```

**Response:**

- **Success (200)**: ZIP file download
- **Error (404)**:

```json
{
  "detail": "Batch output not found"
}
```

---

### 5. Get Template Configuration (Legacy)

**GET** `/api/v1/template`

Get the currently active template configuration. This is a legacy endpoint. For new integrations, use `/api/v1/templates/active`.

**Response:**

```json
{
  "schema_version": "1.0.0",
  "template_id": "tmpl_company_standard_v1",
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
  "sections": [
    {
      "id": "summary",
      "label": null,
      "order": 10
    },
    {
      "id": "skills",
      "label": "TECHNICAL COMPETENCIES",
      "order": 20
    },
    {
      "id": "experience",
      "label": "PROFESSIONAL EXPERIENCE",
      "order": 30
    },
    {
      "id": "education",
      "label": "EDUCATION",
      "order": 40
    }
  ]
}
```

**Example:**

```javascript
const response = await fetch("http://localhost:8000/api/v1/template");
const template = await response.json();
console.log("Template sections:", template.sections);
```

---

### 6. Template Management

The template management API allows you to upload, list, retrieve, and manage resume templates. Templates can be uploaded as DOCX, PDF, DOTX, TXT, or JSON files.

#### 6.1. List All Templates

**GET** `/api/v1/templates`

Returns a list of all available templates and the currently active template ID.

**Response:**

```json
{
  "templates": [
    {
      "template_id": "default",
      "name": "Company Standard Resume Format",
      "created_at": "2026-01-14T12:00:00Z",
      "updated_at": "2026-01-14T12:00:00Z",
      "is_default": true,
      "locked": true,
      "original_file_type": ".docx",
      "original_filename": "template.docx"
    },
    {
      "template_id": "custom-template-uuid",
      "name": "Custom Template",
      "created_at": "2026-01-14T12:00:00Z",
      "updated_at": "2026-01-14T12:00:00Z",
      "is_default": false,
      "locked": false,
      "original_file_type": ".pdf",
      "original_filename": "custom_template.pdf"
    }
  ],
  "active_template_id": "default"
}
```

**Example:**

```javascript
const response = await fetch("http://localhost:8000/api/v1/templates");
const data = await response.json();
console.log("Templates:", data.templates);
console.log("Active:", data.active_template_id);
```

#### 6.2. Get Specific Template

**GET** `/api/v1/templates/{template_id}`

Returns the full template configuration for a specific template.

**Parameters:**

- `template_id` (path): The ID of the template to retrieve

**Response:**

Same format as Get Template Configuration (section 5), including the full template structure.

**Example:**

```javascript
const templateId = "custom-template-uuid";
const response = await fetch(
  `http://localhost:8000/api/v1/templates/${templateId}`
);
const template = await response.json();
```

#### 6.3. Get Active Template

**GET** `/api/v1/templates/active`

Returns the currently active template configuration.

**Response:**

Same format as Get Template Configuration (section 5).

**Example:**

```javascript
const response = await fetch("http://localhost:8000/api/v1/templates/active");
const template = await response.json();
```

#### 6.4. Set Active Template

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

**Example:**

```javascript
const response = await fetch("http://localhost:8000/api/v1/templates/active", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
  },
  body: JSON.stringify({ template_id: "custom-template-uuid" }),
});
```

#### 6.5. Upload Template from File

**POST** `/api/v1/templates/upload`

Uploads a template from a file (DOCX, PDF, DOTX, TXT, or JSON). The file is automatically converted to JSON format for storage, and the original file is preserved.

**Supported File Types:**

- `.docx` - Word document template
- `.dotx` - Word template file
- `.pdf` - PDF template
- `.txt` - Plain text template
- `.json` - JSON template configuration (legacy support)

**Request:**

- **Method**: POST
- **Content-Type**: `multipart/form-data`
- **Body**:
  - `file` (required): Template file in any supported format
  - `name` (optional): Custom name for the template

**Response:**

```json
{
  "template_id": "uploaded-template-uuid",
  "message": "Template uploaded and converted successfully",
  "file_type": ".docx",
  "template": {
    "schema_version": "1.0.0",
    "template_id": "uploaded-template-uuid",
    "name": "My Custom Template",
    "locked": false,
    "ats_mode": true,
    "typography": {
      /* ... */
    },
    "branding": {
      /* ... */
    },
    "sections": [
      /* ... */
    ]
  }
}
```

**Example:**

```javascript
const formData = new FormData();
formData.append("file", fileInput.files[0]); // Can be .docx, .pdf, .txt, .dotx
formData.append("name", "My Template");

const response = await fetch("http://localhost:8000/api/v1/templates/upload", {
  method: "POST",
  body: formData,
});

const data = await response.json();
console.log("Uploaded template:", data.template_id);
```

#### 6.6. Download Original Template File

**GET** `/api/v1/templates/{template_id}/original`

Downloads the original template file as it was uploaded (DOCX, PDF, TXT, etc.).

**Parameters:**

- `template_id` (path): The ID of the template

**Response:**

- **Success (200)**: File download (original file format)
- **Error (404)**: Template or original file not found

**Example:**

```javascript
const templateId = "custom-template-uuid";
const response = await fetch(
  `http://localhost:8000/api/v1/templates/${templateId}/original`
);

if (response.ok) {
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "template.docx"; // or .pdf, .txt, etc.
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
}
```

#### 6.7. Delete Template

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

**Example:**

```javascript
const templateId = "custom-template-uuid";
const response = await fetch(
  `http://localhost:8000/api/v1/templates/${templateId}`,
  {
    method: "DELETE",
  }
);

if (!response.ok) {
  const error = await response.json();
  console.error("Delete failed:", error.detail);
}
```

---

### 7. Get Security Checklist

**GET** `/api/v1/security/checklist`

Get security compliance checklist validation results.

**Response:**

```json
{
  "timestamp": "2024-01-13T12:00:00Z",
  "summary": {
    "total": 10,
    "pass": 8,
    "fail": 1,
    "warning": 1,
    "n/a": 0
  },
  "categories": {
    "Data Handling & Privacy": {
      "pass": 2,
      "fail": 0,
      "warning": 0,
      "n/a": 0
    }
  },
  "items": [
    {
      "category": "Data Handling & Privacy",
      "item": "Auto-delete enabled",
      "description": "Automatic deletion of uploaded files and outputs",
      "status": "pass",
      "required": true,
      "details": ""
    }
  ]
}
```

---

### 8. Get Performance Metrics

**GET** `/api/v1/metrics`

Get performance and operational metrics.

**Response:**

```json
{
  "counters": {
    "batch.upload.count": 42,
    "batch.process.count": 42
  },
  "timers": {
    "batch.process.duration": {
      "count": 42,
      "min": 1250.5,
      "max": 3450.2,
      "avg": 2150.8,
      "p50": 2100.0,
      "p95": 3200.0,
      "p99": 3400.0
    }
  },
  "gauges": {
    "system.memory_mb": 512.5
  },
  "timestamp": "2024-01-13T12:00:00Z"
}
```

---

## Error Handling

### HTTP Status Codes

- **200 OK**: Request successful
- **400 Bad Request**: Invalid request data (validation errors)
- **401 Unauthorized**: Authentication failed
- **404 Not Found**: Resource not found
- **500 Internal Server Error**: Server error

### Error Response Format

```json
{
  "detail": "Error message or error object"
}
```

### Example Error Handling

```javascript
async function apiCall(url, options) {
  try {
    const response = await fetch(url, options);

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    if (error instanceof TypeError) {
      // Network error
      console.error("Network error:", error);
      throw new Error("Unable to connect to server");
    }
    throw error;
  }
}
```

---

## Complete Integration Example

### React Component Example

```jsx
import React, { useState } from "react";

const ResumeFormatter = () => {
  const [files, setFiles] = useState([]);
  const [jobStatus, setJobStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const API_BASE_URL = "http://localhost:8000";

  const handleFileChange = (e) => {
    setFiles(Array.from(e.target.files));
  };

  const uploadAndProcess = async () => {
    if (files.length === 0) {
      setError("Please select at least one file");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      files.forEach((file) => {
        formData.append("files", file);
      });

      const response = await fetch(
        `${API_BASE_URL}/api/v1/batch/upload?output_format=pdf&template_id=custom-template-uuid`,
        {
          method: "POST",
          headers: {
            "X-User-ID": "user123",
          },
          body: formData,
        }
      );

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(
          errorData.detail?.errors?.join(", ") || "Upload failed"
        );
      }

      const result = await response.json();
      setJobStatus(result);

      // Auto-download if completed
      if (result.status === "completed") {
        downloadBatch(result.job_id);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const downloadBatch = async (jobId) => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/api/v1/batch/${jobId}/download`,
        {
          headers: {
            "X-User-ID": "user123",
          },
        }
      );

      if (!response.ok) {
        throw new Error("Download failed");
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `resumes_${jobId}.zip`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <input
        type="file"
        multiple
        accept=".pdf,.docx,.doc"
        onChange={handleFileChange}
      />
      <button onClick={uploadAndProcess} disabled={loading}>
        {loading ? "Processing..." : "Upload and Process"}
      </button>

      {error && <div style={{ color: "red" }}>{error}</div>}

      {jobStatus && (
        <div>
          <h3>Job Status: {jobStatus.status}</h3>
          <p>Total: {jobStatus.total_files}</p>
          <p>Successful: {jobStatus.successful_files}</p>
          <p>Failed: {jobStatus.failed_files}</p>

          {jobStatus.status === "completed" && (
            <button onClick={() => downloadBatch(jobStatus.job_id)}>
              Download ZIP
            </button>
          )}
        </div>
      )}
    </div>
  );
};

export default ResumeFormatter;
```

---

## Notes for Frontend Developers

1. **File Upload**: Use `FormData` for multipart file uploads
2. **Polling**: For long-running jobs, you may want to poll the job status (not yet implemented)
3. **Error Handling**: Always handle network errors and API errors gracefully
4. **File Validation**: Validate file types and sizes on the frontend before uploading
5. **Progress Tracking**: Consider showing upload progress using XMLHttpRequest or fetch with ReadableStream
6. **Token Management**: Store and refresh authentication tokens securely
7. **CORS**: Ensure CORS is configured if frontend and backend are on different domains

---

## Testing with cURL

### Upload files:

```bash
# Upload with default template
curl -X POST "http://localhost:8000/api/v1/batch/upload?output_format=pdf" \
  -F "files=@resume1.pdf" \
  -F "files=@resume2.docx" \
  -H "X-User-ID: user123"

# Upload with specific template
curl -X POST "http://localhost:8000/api/v1/batch/upload?output_format=pdf&template_id=custom-uuid" \
  -F "files=@resume1.pdf" \
  -F "files=@resume2.docx" \
  -H "X-User-ID: user123"
```

### Download batch:

```bash
curl -X GET "http://localhost:8000/api/v1/batch/{job_id}/download" \
  -H "X-User-ID: user123" \
  -o output.zip
```

### Template Management:

```bash
# List all templates
curl -X GET "http://localhost:8000/api/v1/templates"

# Get specific template
curl -X GET "http://localhost:8000/api/v1/templates/{template_id}"

# Get active template
curl -X GET "http://localhost:8000/api/v1/templates/active"

# Set active template
curl -X POST "http://localhost:8000/api/v1/templates/active" \
  -H "Content-Type: application/json" \
  -d '{"template_id": "custom-uuid"}'

# Upload template
curl -X POST "http://localhost:8000/api/v1/templates/upload" \
  -F "file=@template.docx" \
  -F "name=My Template"

# Download original template file
curl -X GET "http://localhost:8000/api/v1/templates/{template_id}/original" \
  -o template.docx

# Delete template
curl -X DELETE "http://localhost:8000/api/v1/templates/{template_id}"

# Get template (legacy endpoint)
curl -X GET "http://localhost:8000/api/v1/template"
```

---

## Interactive API Documentation

FastAPI automatically generates interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

These provide a web interface to test all endpoints directly from the browser.
