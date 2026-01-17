# Recruiter Formatter - Desktop Application Wireframe Documentation

## Executive Summary

The Recruiter Formatter is a desktop application designed to streamline the process of formatting multiple resume files according to company-specific templates. The application provides a comprehensive interface for file selection, template management, format conversion, and batch processing with real-time status updates.

---

## Application Overview

### Purpose
The Recruiter Formatter serves as a bridge between recruiters and an API-based resume formatting service. It allows users to:
- Upload and manage formatting templates
- Select single or multiple resume files for processing
- Choose output formats (PDF, DOCX, TXT)
- Monitor processing status in real-time
- Download formatted resumes in a convenient ZIP archive

### Target Users
- HR professionals and recruiters processing high volumes of resumes
- Hiring managers standardizing resume formats across candidates
- Recruitment agencies maintaining consistent document formatting
- Organizations with specific resume template requirements

### Key Features
- **Dual Mode Operation**: Single file preview mode or batch processing mode
- **Template Management**: Upload, select, preview, and delete formatting templates
- **Flexible Output**: Support for multiple output formats
- **Real-time Feedback**: Live status updates during processing
- **Batch Download**: Convenient ZIP file delivery of all formatted resumes

---

## Application Structure

### Window Design
The application follows a classic desktop application paradigm with:
- **Window Controls**: Standard macOS-style traffic light buttons (red, yellow, green) in the header
- **Title Bar**: Displays "Recruiter Formatter - Desktop App"
- **Main Content Area**: Light gray background (#f5f5f5) with organized sections
- **Container Background**: Slightly darker gray (#e8e8e8) for depth

### Layout Grid System

The application uses a responsive grid layout with specific organizational principles:

```
┌─────────────────────────────────────────────────────────┐
│                    API STATUS (Full Width)              │
├──────────────────────────┬──────────────────────────────┤
│  FILE SELECTION          │  TEMPLATE OPTIONS            │
│  (Min-height: varies)    │  (Min-height: varies)        │
├──────────────────────────┼──────────────────────────────┤
│  OUTPUT FORMAT           │  TEMPLATE PREVIEW            │
│  (Compact)               │  (Min-height: 150px)         │
├──────────────────────────┴──────────────────────────────┤
│  [SINGLE MODE ONLY - CONDITIONAL ROW]                   │
│  RESUME SELECTED         │  OUTPUT PREVIEW              │
│  (Min-height: 150px)     │  (Min-height: 150px)         │
├─────────────────────────────────────────────────────────┤
│            UPLOAD AND PROCESS BUTTON (Full Width)       │
├─────────────────────────────────────────────────────────┤
│                STATUS (Full Width, Min-height: 100px)   │
├─────────────────────────────────────────────────────────┤
│            DOWNLOAD ZIP BUTTON (Full Width)             │
└─────────────────────────────────────────────────────────┘
```

---

## Detailed Component Breakdown

### 1. API Status Section

**Location**: Top row, full width, left-aligned

**Purpose**: Displays the connection status to the backend API service

**Visual Elements**:
- Section title: "API Status" (small, semibold, gray text)
- Status indicator: Green checkmark icon (lucide-react Check component)
- Status text: "Connected to API" (small, green, medium weight)

**States**:
- **Connected**: Green checkmark with "Connected to API" message
- **Disconnected** (implied): Would show red icon with error message
- **Connecting** (implied): Would show loading spinner with "Connecting..." message

**Design Notes**:
- Uses a flex layout with small gap (1.5 spacing units)
- Color coding provides immediate visual feedback
- Icon size: 3.5 units (14px equivalent)
- Font size: xs (12px equivalent)

---

### 2. File Selection Section

**Location**: Middle row, left column

**Purpose**: Allows users to select resume files for processing

**Components**:

#### A. Mode Selector
- Label: "Allow multiple:"
- Dropdown control showing current mode: "Single ▼" or "Multiple ▼"
- White background with gray border
- Padding: 3 units horizontal, 1 unit vertical

#### B. Action Buttons
- **Select Files**: Primary file picker button
  - Opens native file dialog
  - White background, gray border
  - Hover state: light gray background
- **Clear**: Secondary action to remove selected files
  - Same styling as Select Files button
  - Positioned adjacent with 2-unit gap

#### C. Selected Files Display Area
- White background box with gray border
- Minimum height: 50px
- Rounded corners
- Padding: 3 units

**Empty State**:
- Gray placeholder text: "No files selected"
- Centered vertically within the box

**Populated State**:
- Vertical list of selected files
- Each file entry includes:
  - FileText icon (3x3 units, gray)
  - Filename in gray text
  - Gap between icon and text: 1.5 units
  - Spacing between entries: 0.5 units

**Design Specifications**:
- Font size: xs (12px)
- Icon size: 3x3 units (12px)
- Border color: #d1d5db (gray-300)
- Border radius: standard (4px)

---

### 3. Output Format Section

**Location**: Middle row, left column (below File Selection)

**Purpose**: Allows users to select the desired output format for processed resumes

**Components**:
- Section title: "Output Format" (semibold, gray)
- Label: "Format:" (inline text)
- Format dropdown: Shows current selection (PDF, DOCX, or TXT) with dropdown arrow
  - White background, gray border
  - Compact padding: 3 units horizontal, 1 unit vertical

**Supported Formats**:
1. **PDF**: Portable Document Format (most common)
2. **DOCX**: Microsoft Word Document
3. **TXT**: Plain text file

**Layout**:
- Horizontal flex layout with 2-unit gap
- Label and dropdown aligned on same line
- Compact design to conserve vertical space

---

### 4. Template Options Section

**Location**: Middle row, right column

**Purpose**: Manages formatting templates used for resume processing

**Button Layout**:

#### Row 1 - Upload Button (Standalone)
- **Upload Button**:
  - Upload icon (lucide-react Upload, 3x3 units)
  - Text: "Upload"
  - White background, gray border
  - Icon + text layout with 1-unit gap
  - Hover state: light gray background

#### Row 2 - Management Buttons (Grouped)
- **Select Button**:
  - Opens template library/picker
  - White background, gray border
  - Standard button styling

- **List Button**:
  - Shows list of available templates
  - White background, gray border
  - Same styling as Select button

- **Delete Button** (Destructive Action):
  - Red background (#ef4444)
  - White text
  - Red border (#dc2626)
  - Trash icon (lucide-react Trash2, 3x3 units)
  - Hover state: darker red (#dc2626)
  - Positioned at the right end of the row

**Spacing**: 2-unit gap between all buttons

#### Current Template Display Area
- White background box with gray border
- Minimum height: 50px
- Rounded corners
- Padding: 3 units

**Empty State**:
- Gray placeholder text: "No template uploaded"

**Populated State**:
- FileText icon (3x3 units)
- Template filename (e.g., "company_template.docx")
- Horizontal layout with 1.5-unit gap
- Gray text color

---

### 5. Template Preview Section

**Location**: Middle row, right column (below Template Options)

**Purpose**: Provides visual preview of the currently selected formatting template

**Dimensions**:
- Minimum height: 150px (specified requirement)
- White background with gray border
- Rounded corners
- Padding: 3 units

**Empty State**:
- Centered gray text: "No template to preview"
- Vertically and horizontally centered

**Populated State**:
- Document icon representation:
  - Gray background box (12x16 units)
  - Light gray with gray border
  - FileText icon centered (6x6 units, gray)
  - Rounded corners
- Template filename below icon
  - Extra small font (10px)
  - Gray text
  - 1-unit spacing above text

**Layout**:
- Flex container with center alignment
- Vertical stacking with 1-unit spacing
- Content centered both horizontally and vertically

---

### 6. Resume Selected Section (Single Mode Only)

**Location**: Additional row between middle and bottom sections (conditional)

**Visibility**: Only displayed when "Allow multiple" is set to "Single"

**Purpose**: Shows detailed information about the single selected resume file

**Dimensions**:
- Minimum height: 150px
- White background with gray border
- Rounded corners
- Padding: 3 units

**Empty State**:
- Centered gray text: "No resume selected"

**Populated State**:
- **File Header**:
  - FileText icon (3x3 units)
  - Filename in semibold gray text
  - Horizontal layout with 1.5-unit gap

- **File Metadata** (stacked vertically):
  - Size: "245 KB" (example)
  - Type: "PDF Document"
  - Pages: "2"
  - Extra small font (10px)
  - Light gray text (#6b7280)
  - 0.5-unit spacing between lines

**Layout**:
- Full width of left column
- Vertical stacking with 2-unit gap between header and metadata
- Left-aligned content

---

### 7. Output Preview Section (Single Mode Only)

**Location**: Additional row between middle and bottom sections, right column (conditional)

**Visibility**: Only displayed when "Allow multiple" is set to "Single"

**Purpose**: Shows preview of what the formatted output will look like

**Dimensions**:
- Minimum height: 150px
- White background with gray border
- Rounded corners
- Padding: 3 units

**Conditional States**:

#### State 1: No Resume Selected
- Centered text: "Select a resume to preview"
- Gray placeholder color

#### State 2: Resume Selected, No Template
- Centered text: "Upload template to preview output"
- Gray placeholder color

#### State 3: Ready for Preview (Resume + Template)
- **Document icon representation**:
  - Gray background box (12x16 units)
  - Light gray with gray border
  - FileText icon centered (6x6 units, blue color)
  - Rounded corners

- **Preview Information**:
  - Primary text: "Formatted {FORMAT}" (e.g., "Formatted PDF")
  - Secondary text: "Preview after processing"
  - Extra small fonts (10px and 9px)
  - Gray text colors
  - Centered alignment
  - 1-unit spacing between elements

**Layout**:
- Flex container with center alignment
- Vertical stacking
- Content centered both horizontally and vertically

**Design Purpose**:
- Provides visual confirmation of output format before processing
- Helps users verify their selections
- Blue icon color indicates "ready" state

---

### 8. Upload and Process Button

**Location**: Full width, between preview sections and status area

**Purpose**: Primary action button to initiate the resume formatting process

**Dimensions**:
- Full width (100%)
- Vertical padding: 2 units
- Font size: xs (12px)
- Font weight: medium
- Rounded corners
- Border styling

**States**:

#### Idle State (Default)
- White background
- Gray border (#d1d5db)
- Dark gray text (#111827)
- Text: "Upload and Process"
- Hover effect: light gray background (#f9fafb)
- Cursor: pointer

#### Processing State
- Light blue background (#dbeafe)
- Blue border (#93c5fd)
- Blue text (#1d4ed8)
- Text: "Processing..."
- Spinner icon (lucide-react Loader2, 3.5x3.5 units)
- Animated spinning icon
- Horizontal layout with 2-unit gap between icon and text
- Cursor: not-allowed
- Button disabled

**Interaction Behavior**:
- Enabled when: files are selected AND template is uploaded
- Disabled when: missing files OR missing template OR currently processing
- On click: Initiates API call to process files
- During processing: Button disabled, shows loading state

**Layout**:
- Flex container with center alignment
- Horizontal gap: 2 units (between icon and text)
- Content centered horizontally

---

### 9. Status Section

**Location**: Near bottom, full width

**Purpose**: Displays real-time feedback and processing updates to the user

**Dimensions**:
- Full width
- Minimum height: 100px
- White background with gray border
- Rounded corners
- Padding: 3 units

**States**:

#### Empty State
- Gray placeholder text: "No status updates"
- Font size: xs (12px)

#### Active Status States

**File Selection Update**:
```
Selected 3 file(s)
```

**Processing Update**:
```
Processing files... Please wait.
```

**Success Update**:
```
✓ Successfully processed 3 file(s) in DOCX format. 
Files are ready for download.
```

**Download Complete Update**:
```
✓ Successfully processed 3 file(s) in DOCX format. 
Files are ready for download.

✓ Download complete! formatted_resumes.zip saved to Downloads.
```

**Text Formatting**:
- Gray text (#374151)
- Font size: xs (12px)
- Multi-line support with `whitespace-pre-line`
- Left-aligned
- Line breaks preserved between status messages

**Update Pattern**:
- Status messages append over time
- Success indicators use checkmark (✓) prefix
- File counts and format types are dynamic
- Clear, concise messaging
- Non-technical language for user accessibility

---

### 10. Download ZIP Button

**Location**: Bottom of application, full width

**Purpose**: Final action to download all formatted resume files as a compressed archive

**Dimensions**:
- Full width (100%)
- Vertical padding: 2 units
- Font size: xs (12px)
- Font weight: medium
- Rounded corners
- Border styling

**States**:

#### Disabled State (Default)
- Light gray background (#e5e7eb)
- Gray border (#d1d5db)
- Light gray text (#9ca3af)
- Download icon (3.5x3.5 units, gray)
- Text: "Download ZIP"
- Cursor: not-allowed
- Button disabled

#### Enabled State (After Processing Complete)
- Green background (#22c55e)
- Dark green border (#16a34a)
- White text
- Download icon (lucide-react Download, 3.5x3.5 units, white)
- Text: "Download ZIP"
- Hover effect: darker green (#16a34a)
- Cursor: pointer

**Interaction Behavior**:
- Disabled until: processing is complete AND files are ready
- Enabled when: status shows "Successfully processed" message
- On click: Initiates download of ZIP file
- After download: Status updates to show "Download complete" message

**Layout**:
- Flex container with center alignment
- Horizontal gap: 2 units (between icon and text)
- Content centered horizontally
- Icon positioned to left of text

**File Naming Convention** (implied):
- Format: `formatted_resumes.zip`
- Contains: All processed resume files in selected output format
- Location: User's default Downloads folder

---

## User Flow and Interaction Sequences

### Complete Workflow (Multiple Mode)

#### Stage 1: Initial Setup
1. User opens application
2. API status automatically checks connection
3. Green checkmark appears: "Connected to API"
4. All sections visible but empty
5. Process button disabled

#### Stage 2: Template Configuration
1. User clicks "Upload" button in Template Options
2. Native file picker opens
3. User selects template file (e.g., `.docx`, `.pdf`)
4. Template filename appears in display area
5. Template Preview section updates with document icon

**Alternative**: User clicks "Select" or "List" to choose from existing templates

#### Stage 3: File Selection
1. User confirms "Allow multiple" is set to "Multiple"
2. User clicks "Select Files" button
3. Native file picker opens with multi-select enabled
4. User selects multiple resume files
5. Files appear as list in display area with FileText icons
6. Status updates: "Selected X file(s)"

#### Stage 4: Format Selection
1. User clicks Output Format dropdown
2. Menu shows: PDF, DOCX, TXT
3. User selects desired format
4. Dropdown updates to show selection

#### Stage 5: Processing
1. User clicks "Upload and Process" button
2. Button changes to processing state:
   - Spinner appears
   - Text changes to "Processing..."
   - Button disabled
3. Status updates: "Processing files... Please wait."
4. Backend API processes each file
5. Time varies based on file count and size

#### Stage 6: Completion
1. Processing completes
2. Button returns to idle state
3. Status updates: "✓ Successfully processed X file(s) in [FORMAT] format. Files are ready for download."
4. Download ZIP button changes from gray to green
5. Download ZIP button becomes clickable

#### Stage 7: Download
1. User clicks green "Download ZIP" button
2. Browser initiates download of `formatted_resumes.zip`
3. Status appends: "✓ Download complete! formatted_resumes.zip saved to Downloads."
4. User can start new batch or close application

---

### Single File Workflow (Single Mode)

#### Key Differences from Multiple Mode:

**Stage 1: Mode Selection**
- User changes "Allow multiple" dropdown to "Single"
- Two additional preview sections appear:
  - Resume Selected (left column)
  - Output Preview (right column)

**Stage 3: File Selection (Modified)**
- User clicks "Select Files" button
- File picker opens in single-select mode
- User selects ONE resume file
- File appears in File Selection display area
- **NEW**: Resume Selected section populates with:
  - Filename with FileText icon
  - File metadata: Size, Type, Pages
- **NEW**: Output Preview section shows:
  - Preview document icon (if template uploaded)
  - Text: "Formatted [FORMAT]"
  - Subtext: "Preview after processing"

**Enhanced Preview Experience**:
- Users see detailed information about their selected resume
- Visual preview of what the output will look like
- Better confidence before processing
- Ideal for careful, one-at-a-time processing

**All other stages**: Follow same pattern as Multiple Mode

---

## Processing States and Visual Feedback

### State Machine

```
IDLE
  ↓ (user clicks "Upload and Process")
PROCESSING
  ↓ (API returns success)
COMPLETE
  ↓ (user clicks "Download ZIP")
DOWNLOADED
  ↓ (user can start new batch)
IDLE
```

### Visual Indicators by State

| State | Button Text | Button Style | Status Message | Download Button |
|-------|------------|--------------|----------------|-----------------|
| IDLE | "Upload and Process" | White bg, gray border | "No status updates" or "Selected X file(s)" | Disabled (gray) |
| PROCESSING | "Processing..." | Light blue bg, blue border | "Processing files... Please wait." | Disabled (gray) |
| COMPLETE | "Upload and Process" | White bg, gray border | "✓ Successfully processed..." | Enabled (green) |
| DOWNLOADED | "Upload and Process" | White bg, gray border | Success + "✓ Download complete..." | Enabled (green) |

---

## Mode Comparison

### Single Mode
**Use Cases**:
- Quality control and careful review
- High-stakes resumes (executive positions)
- Testing new templates
- Learning the system

**Features**:
- Detailed file metadata display
- Output format preview before processing
- One-at-a-time processing
- Enhanced visual feedback
- Lower error risk

**Interface Additions**:
- Resume Selected section (150px min-height)
- Output Preview section (150px min-height)
- More vertical space required

---

### Multiple Mode (Default)
**Use Cases**:
- High-volume recruitment
- Batch processing job applications
- Time-sensitive hiring drives
- Standardizing resume database

**Features**:
- Multi-file selection
- Batch processing
- Streamlined interface
- Faster workflow
- ZIP archive output

**Interface Benefits**:
- Compact layout
- Less scrolling required
- Focus on throughput over preview
- Professional batch processing UI

---

## Technical Specifications

### Typography
- **Headings**: 
  - Font size: xs (12px)
  - Font weight: semibold (600)
  - Color: #374151 (gray-700)
  - Margin bottom: 2 units (8px)

- **Body Text**:
  - Font size: xs (12px)
  - Font weight: normal (400)
  - Color: #374151 (gray-700)

- **Placeholder Text**:
  - Font size: xs (12px)
  - Color: #9ca3af (gray-400)

- **Metadata Text**:
  - Font size: 10px
  - Color: #6b7280 (gray-500)

### Color Palette

**Neutral Colors**:
- Background: #f5f5f5 (light gray)
- Container: #e8e8e8 (medium gray)
- Borders: #d1d5db (gray-300)
- Text: #374151 (gray-700)
- Placeholder: #9ca3af (gray-400)
- White: #ffffff

**Status Colors**:
- Success Green: #22c55e (bg), #16a34a (border)
- Processing Blue: #dbeafe (bg), #93c5fd (border), #1d4ed8 (text)
- Danger Red: #ef4444 (bg), #dc2626 (border)
- API Connected: #16a34a (green-600)

**Window Controls** (macOS Style):
- Close: #ff5f57 (red)
- Minimize: #ffbd2e (yellow)
- Maximize: #28ca42 (green)

### Spacing System
- **Small gap**: 1 unit (4px)
- **Medium gap**: 2 units (8px)
- **Large gap**: 4 units (16px)
- **Section spacing**: 4 units between major sections

### Border Radius
- Standard: 4px (rounded)
- Large: 8px (rounded-lg)

### Icon Sizes
- **Small**: 3x3 units (12px) - inline with text
- **Medium**: 3.5x3.5 units (14px) - buttons
- **Large**: 6x6 units (24px) - preview areas

### Minimum Heights (Specified Requirements)
- File Selection display: 50px
- Template display: 50px
- Template Preview: 150px
- Resume Selected: 150px
- Output Preview: 150px
- Status section: 100px

---

## Responsive Considerations

### Desktop-First Design
- Optimized for 1024px+ width screens
- Two-column grid layout in middle section
- All sections clearly visible without scrolling

### Tablet Adaptations (Implied)
- Maintain two-column layout on landscape tablets
- May require slight horizontal scrolling on portrait tablets

### Mobile Considerations (Future)
- Would require single-column stack
- Preview sections might be collapsible
- Button sizes would increase for touch targets

---

## Accessibility Features

### Keyboard Navigation
- All buttons are keyboard-accessible
- Tab order follows visual hierarchy (top to bottom, left to right)
- Enter/Space activates buttons

### Visual Hierarchy
- Clear section headings
- Consistent spacing and alignment
- Color coding for different states
- Icons paired with text labels

### Color Contrast
- Text meets WCAG AA standards
- Status colors have sufficient contrast
- Disabled states clearly distinguishable

### Screen Reader Considerations
- Semantic HTML structure implied
- Icons would have aria-labels
- Status updates would announce to screen readers
- Button states clearly indicated

---

## Error Handling (Implied Scenarios)

### API Connection Failure
- Red X icon instead of green check
- Status message: "Failed to connect to API. Please check your connection."
- Process button remains disabled
- User must resolve connection before proceeding

### File Upload Errors
- Status message: "❌ Error uploading file: [filename]. Please try again."
- Process button enabled to retry
- Failed files highlighted in red in file list

### Processing Errors
- Status message: "❌ Error processing [filename]: [error message]"
- Partial success possible: "Processed 2 of 3 files. 1 file failed."
- Download button enabled for successful files
- Failed files listed in status area

### Template Errors
- Status message: "❌ Invalid template format. Please upload a .docx or .pdf file."
- Template display cleared
- Template Preview shows error state

---

## Data Flow Architecture

### Frontend → Backend
```json
{
  "files": [
    "base64_encoded_file_data_1",
    "base64_encoded_file_data_2"
  ],
  "template": "base64_encoded_template_data",
  "output_format": "PDF"
}
```

### Backend → Frontend (Success)
```json
{
  "status": "success",
  "processed_files": 3,
  "format": "PDF",
  "download_url": "https://api.example.com/download/abc123",
  "zip_filename": "formatted_resumes.zip"
}
```

### Backend → Frontend (Error)
```json
{
  "status": "error",
  "message": "Failed to process file: resume_john_doe.pdf",
  "error_code": "INVALID_FILE_FORMAT"
}
```

---

## Future Enhancement Opportunities

### Feature Additions
1. **Template Library**: Cloud storage of frequently-used templates
2. **Preview Thumbnails**: Visual preview of actual document content
3. **Progress Bar**: Granular progress during batch processing
4. **File Reordering**: Drag-and-drop reordering of processing queue
5. **Preset Configurations**: Save format/template combinations
6. **Undo/Redo**: Revert file selections or template changes
7. **Dark Mode**: Alternative color scheme for low-light use
8. **History Log**: Record of previously processed batches
9. **Email Delivery**: Option to email ZIP instead of download
10. **Cloud Sync**: Save templates and settings across devices

### UX Improvements
1. **Drag-and-Drop Files**: Drag files directly onto File Selection area
2. **Template Drag-and-Drop**: Drag templates onto Template Options
3. **Inline Editing**: Edit filenames before processing
4. **Bulk Actions**: Select/deselect all files at once
5. **Keyboard Shortcuts**: Power user keyboard commands
6. **Tooltips**: Hover explanations for all buttons and options

### Technical Enhancements
1. **Caching**: Cache processed files for quick re-download
2. **Compression Options**: Let users choose ZIP compression level
3. **Encryption**: Password-protect sensitive resume ZIPs
4. **API Key Management**: Let users manage their own API keys
5. **Offline Mode**: Queue jobs when API is unavailable
6. **Multi-language**: Internationalization support

---

## Design Philosophy

### Principles
1. **Clarity Over Cleverness**: Every element has a clear, obvious purpose
2. **Progressive Disclosure**: Show complexity only when needed (Single vs Multiple mode)
3. **Consistent Feedback**: Every action provides immediate visual response
4. **Error Prevention**: Disabled states prevent invalid operations
5. **Efficiency**: Minimal clicks required for complete workflow

### User-Centric Decisions
- **Two-column layout**: Reduces vertical scrolling, improves scannability
- **Mode switcher at top**: Immediate access to major functional change
- **Large buttons**: Easy to click, reduces errors
- **Status area prominence**: Users always know what's happening
- **Color-coded actions**: Green = safe/success, Red = destructive, Blue = in-progress

---

## Conclusion

The Recruiter Formatter wireframe represents a well-thought-out desktop application design that balances power and simplicity. The dual-mode approach (Single vs Multiple) accommodates both careful, detail-oriented users and high-volume batch processors. Clear visual hierarchy, consistent component styling, and comprehensive status feedback create a professional tool that inspires confidence.

The grid-based layout ensures all critical information is visible without overwhelming the user, while the processing state machine provides clear feedback at every stage of the workflow. This design prioritizes the recruiter's workflow efficiency while maintaining the flexibility to handle diverse use cases.

---

## Appendix: Component Hierarchy

```
App
├── Window Controls
│   ├── Close Button (Red)
│   ├── Minimize Button (Yellow)
│   └── Maximize Button (Green)
├── Title Bar
├── Main Content Container
│   ├── API Status Section
│   │   ├── Section Heading
│   │   └── Status Indicator (Icon + Text)
│   ├── Middle Row (2 Columns)
│   │   ├── Left Column
│   │   │   ├── File Selection Section
│   │   │   │   ├── Section Heading
│   │   │   │   ├── Mode Selector Dropdown
│   │   │   │   ├── Button Group
│   │   │   │   │   ├── Select Files Button
│   │   │   │   │   └── Clear Button
│   │   │   │   └── File List Display Area
│   │   │   └── Output Format Section
│   │   │       ├── Section Heading
│   │   │       └── Format Dropdown
│   │   └── Right Column
│   │       ├── Template Options Section
│   │       │   ├── Section Heading
│   │       │   ├── Button Row 1
│   │       │   │   └── Upload Button (with icon)
│   │       │   ├── Button Row 2
│   │       │   │   ├── Select Button
│   │       │   │   ├── List Button
│   │       │   │   └── Delete Button (red, with icon)
│   │       │   └── Template Display Area
│   │       └── Template Preview Section
│   │           ├── Section Heading
│   │           └── Preview Display Area
│   ├── Single Mode Row (Conditional, 2 Columns)
│   │   ├── Resume Selected Section
│   │   │   ├── Section Heading
│   │   │   └── Resume Details Display
│   │   └── Output Preview Section
│   │       ├── Section Heading
│   │       └── Output Preview Display
│   ├── Upload and Process Button
│   ├── Status Section
│   │   ├── Section Heading
│   │   └── Status Message Display Area
│   └── Download ZIP Button
```

---

**Document Version**: 1.0  
**Last Updated**: January 2026  
**Wireframe Application**: Recruiter Formatter Desktop Application  
**Design Status**: Wireframe/Prototype Stage
