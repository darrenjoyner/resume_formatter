"""PyQt6 Desktop Application for Recruiter Formatter"""

import sys
import json
import tempfile
import zipfile
import subprocess
import time
import os
import shutil
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QTextEdit, QComboBox,
    QProgressBar, QMessageBox, QGroupBox, QListWidget, QListWidgetItem,
    QMenuBar, QMenu, QDialog, QGridLayout, QLineEdit, QInputDialog,
    QSizePolicy, QScrollArea, QCheckBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QEvent, QTimer
from PyQt6.QtGui import QFont, QCloseEvent

from api_client import APIClient


class UploadWorker(QThread):
    """Background worker for file upload"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, api_client: APIClient, file_paths: List[Path], output_format: str, template_id: Optional[str] = None):
        super().__init__()
        self.api_client = api_client
        self.file_paths = file_paths
        self.output_format = output_format
        self.template_id = template_id
    
    def run(self):
        try:
            result = self.api_client.upload_batch(
                self.file_paths,
                output_format=self.output_format,
                template_id=self.template_id
            )
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class ResumeFormatterApp(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.api_client = APIClient()
        self.selected_files: List[Path] = []
        self.current_job_id: Optional[str] = None
        self.upload_worker: Optional[UploadWorker] = None
        self.templates: List[Dict[str, Any]] = []
        self.current_template_id: Optional[str] = None
        self.current_template_name: Optional[str] = None
        self.single_mode: bool = True  # Default to Single mode
        self.last_upload_result: Optional[Dict[str, Any]] = None
        self.backend_process: Optional[subprocess.Popen] = None
        
        self.init_ui()
        
        # Start backend server (after UI is initialized so status_label exists)
        # The startup timer will call check_api_connection when backend is ready
        self.start_backend_server()
    
    def start_backend_server(self):
        """Start the backend server as a subprocess"""
        try:
            # Update status label if available
            if hasattr(self, 'status_label'):
                self.status_label.setText("Starting backend server...")
                self.status_label.setStyleSheet("color: orange; font-weight: bold;")
            
            # Path to backend directory (sibling directory)
            current_dir = Path(__file__).parent
            backend_dir = current_dir.parent / "api"
            
            if not backend_dir.exists():
                    error_msg = "⚠ Backend directory not found. Please ensure backend is available."
                    self.log_status(error_msg)
                    if hasattr(self, 'status_label'):
                        self.status_label.setText(error_msg)
                        self.status_label.setStyleSheet("color: red; font-weight: bold;")
                    return
            
            # Check if backend is already running
            health_check_result = self.api_client.health_check()
            
            if health_check_result:
                self.log_status("✓ Backend server already running")
                if hasattr(self, 'status_label'):
                    self.status_label.setText("✓ Connected to API")
                    self.status_label.setStyleSheet("color: green; font-weight: bold;")
                return
            
            # Start backend server
            self.log_status("Starting backend server...")
            
            # Try to find the right Python to use for the backend
            # Check if backend has its own venv
            backend_venv_python = backend_dir / "venv" / "bin" / "python"
            python_cmd = None
            
            if backend_venv_python.exists():
                python_cmd = str(backend_venv_python)
            else:
                # Try system python3 (not venv python)
                # On macOS, system python3 is usually at /usr/bin/python3
                system_python3 = Path("/usr/bin/python3")
                if system_python3.exists():
                    python_cmd = str(system_python3)
                else:
                    # Fallback: try to find python3 in PATH but outside venv
                    python3_path = shutil.which("python3")
                    if python3_path and "venv" not in python3_path:
                        python_cmd = python3_path
                    else:
                        # Last resort: use system python3 directly
                        python_cmd = "/usr/bin/python3"
            
            if not python_cmd:
                error_msg = "⚠ Could not find suitable Python for backend. Please ensure backend dependencies are installed."
                self.log_status(error_msg)
                if hasattr(self, 'status_label'):
                    self.status_label.setText(error_msg)
                    self.status_label.setStyleSheet("color: red; font-weight: bold;")
                return
            
            # Start the backend process
            backend_cmd = [python_cmd, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
            
            # Prepare environment - unset DEBUG if it's set to invalid value (not boolean)
            env = os.environ.copy()
            if env.get("DEBUG") and env.get("DEBUG").upper() not in ("TRUE", "FALSE", "1", "0", "YES", "NO"):
                # Remove DEBUG if it's not a valid boolean value (e.g., "WARN")
                env.pop("DEBUG", None)
            
            self.backend_process = subprocess.Popen(
                backend_cmd,
                cwd=str(backend_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env
            )
            
            # Use QTimer to check connection asynchronously (non-blocking)
            self.startup_timer = QTimer()
            self.startup_timer.timeout.connect(self._check_backend_startup)
            self.startup_attempts = 0
            self.max_startup_attempts = 20  # 20 attempts * 0.5s = 10 seconds max
            self.startup_timer.start(500)  # Check every 500ms
            
        except Exception as e:
            error_msg = f"✗ Failed to start backend server: {str(e)}"
            self.log_status(error_msg)
            if hasattr(self, 'status_label'):
                self.status_label.setText(error_msg)
                self.status_label.setStyleSheet("color: red; font-weight: bold;")
    
    def _check_backend_startup(self):
        """Check if backend has started (called by timer)"""
        self.startup_attempts += 1
        
        # Check process status
        process_dead = False
        if self.backend_process:
            process_returncode = self.backend_process.poll()
            if process_returncode is not None:
                process_dead = True
        
        health_result = self.api_client.health_check()
        
        if health_result:
            # Backend is ready!
            self.startup_timer.stop()
            self.log_status("✓ Backend server started successfully")
            if hasattr(self, 'status_label'):
                self.status_label.setText("✓ Connected to API")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
            self.check_api_connection()
            return
        
        if self.startup_attempts >= self.max_startup_attempts or process_dead:
            # Timeout or process died
            self.startup_timer.stop()
            if process_dead:
                self.log_status("⚠ Backend process exited unexpectedly")
            else:
                self.log_status("⚠ Backend server may not have started properly")
            if hasattr(self, 'status_label'):
                self.status_label.setText("✗ Cannot connect to API (is it running?)")
                self.status_label.setStyleSheet("color: red; font-weight: bold;")
            self.check_api_connection()
    
    def stop_backend_server(self):
        """Stop the backend server subprocess"""
        if self.backend_process:
            try:
                self.log_status("Stopping backend server...")
                self.backend_process.terminate()
                
                # Wait for graceful shutdown
                try:
                    self.backend_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    # Force kill if it doesn't terminate
                    self.backend_process.kill()
                    self.backend_process.wait()
                
                self.log_status("✓ Backend server stopped")
            except Exception as e:
                self.log_status(f"⚠ Error stopping backend server: {str(e)}")
            finally:
                self.backend_process = None
    
    def closeEvent(self, event: QCloseEvent):
        """Handle window close event - stop backend server"""
        self.stop_backend_server()
        event.accept()
    
    def log_status(self, message: str):
        """Add message to status text (works before and after UI initialization)"""
        if hasattr(self, 'status_text'):
            self.status_text.append(message)
            # Auto-scroll to bottom
            scrollbar = self.status_text.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
        else:
            # If UI not initialized yet, print to console
            print(message)
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Recruiter Formatter - Desktop App")
        # Set minimum size for mobile/small screen compatibility (responsive design)
        self.setMinimumSize(400, 600)  # Small enough for mobile-like experiences
        # Explicitly allow resizing by not setting a maximum size
        self.resize(1200, 1000)  # Initial size, larger to accommodate all sections
        self.move(100, 100)  # Position on screen
        
        # Create menu bar
        self.create_menu_bar()
        
        # Create scroll area for responsive design (handles small screens gracefully)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Central widget with proper size policy to allow resizing
        central_widget = QWidget()
        central_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        scroll_area.setWidget(central_widget)
        self.setCentralWidget(scroll_area)
        
        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        central_widget.setLayout(main_layout)
        
        # API Status (Full Width)
        status_group = QGroupBox("API Status")
        status_layout = QVBoxLayout()
        self.status_label = QLabel("Checking connection...")
        self.status_label.setStyleSheet("color: orange; font-weight: bold;")
        status_layout.addWidget(self.status_label)
        status_group.setLayout(status_layout)
        main_layout.addWidget(status_group)
        
        # Two-column grid layout for middle section
        middle_row = QHBoxLayout()
        
        # LEFT COLUMN
        left_column = QVBoxLayout()
        
        # File Selection (Left Column)
        file_group = QGroupBox("File Selection")
        file_layout = QVBoxLayout()
        
        # Mode selector
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("Allow multiple:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Single", "Multiple"])
        self.mode_combo.setCurrentText("Single")
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)
        mode_layout.addWidget(self.mode_combo)
        mode_layout.addStretch()
        file_layout.addLayout(mode_layout)
        
        # File buttons
        file_button_layout = QHBoxLayout()
        self.select_files_btn = QPushButton("Select Files")
        self.select_files_btn.clicked.connect(self.select_files)
        self.clear_files_btn = QPushButton("Clear")
        self.clear_files_btn.clicked.connect(self.clear_files)
        file_button_layout.addWidget(self.select_files_btn)
        file_button_layout.addWidget(self.clear_files_btn)
        file_button_layout.addStretch()
        file_layout.addLayout(file_button_layout)
        
        # File list
        self.file_list = QListWidget()
        self.file_list.setMinimumHeight(50)
        # Removed setMaximumHeight to allow window resizing
        file_layout.addWidget(self.file_list)
        
        file_group.setLayout(file_layout)
        left_column.addWidget(file_group)
        
        # Output Format (Left Column, below File Selection)
        format_group = QGroupBox("Output Format")
        format_layout = QHBoxLayout()
        self.format_combo = QComboBox()
        self.format_combo.addItems(["PDF", "DOCX", "TXT"])
        self.format_combo.setCurrentText("PDF")
        self.format_combo.currentTextChanged.connect(self.on_format_changed)
        format_layout.addWidget(QLabel("Format:"))
        format_layout.addWidget(self.format_combo)
        format_layout.addStretch()
        format_group.setLayout(format_layout)
        left_column.addWidget(format_group)
        
        # RIGHT COLUMN
        right_column = QVBoxLayout()
        
        # Template Options (Right Column)
        template_options_group = QGroupBox("Template Options")
        template_options_layout = QVBoxLayout()
        
        # Upload button (standalone row)
        upload_template_btn = QPushButton("Upload")
        upload_template_btn.clicked.connect(self.upload_template)
        template_options_layout.addWidget(upload_template_btn)
        
        # Management buttons row: Select, List, Download, and Lock checkbox
        mgmt_button_layout = QHBoxLayout()
        select_template_btn = QPushButton("Select")
        select_template_btn.clicked.connect(self.select_template)
        list_template_btn = QPushButton("List")
        list_template_btn.clicked.connect(self.list_templates)
        download_template_btn = QPushButton("Download")
        download_template_btn.clicked.connect(self.download_template)
        mgmt_button_layout.addWidget(select_template_btn)
        mgmt_button_layout.addWidget(list_template_btn)
        mgmt_button_layout.addWidget(download_template_btn)
        
        # Lock checkbox to the right of Download button
        self.lock_template_checkbox = QCheckBox("Lock")
        self.lock_template_checkbox.setEnabled(False)  # Disabled until template is selected
        self.lock_template_checkbox.stateChanged.connect(self.on_lock_template_changed)
        mgmt_button_layout.addWidget(self.lock_template_checkbox)
        mgmt_button_layout.addStretch()
        template_options_layout.addLayout(mgmt_button_layout)
        
        # Template display area
        self.template_display = QLineEdit()
        self.template_display.setReadOnly(True)
        self.template_display.setPlaceholderText("No template uploaded")
        self.template_display.setMinimumHeight(50)
        template_options_layout.addWidget(self.template_display)
        
        # Delete button (below Template display box)
        delete_template_btn = QPushButton("Delete")
        delete_template_btn.setStyleSheet("background-color: #ef4444; color: white; border: 1px solid #dc2626;")
        delete_template_btn.clicked.connect(self.delete_template)
        template_options_layout.addWidget(delete_template_btn)
        
        template_options_group.setLayout(template_options_layout)
        right_column.addWidget(template_options_group)
        
        # Template Preview (Right Column, below Template Options)
        template_preview_group = QGroupBox("Template Preview")
        template_preview_layout = QVBoxLayout()
        self.template_preview_label = QLabel("No template to preview")
        self.template_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.template_preview_label.setMinimumHeight(100)  # Reduced for mobile responsiveness
        self.template_preview_label.setStyleSheet("border: 1px solid #d1d5db; background-color: white; color: #9ca3af;")
        template_preview_layout.addWidget(self.template_preview_label)
        template_preview_group.setLayout(template_preview_layout)
        right_column.addWidget(template_preview_group)
        
        # Add columns to middle row
        middle_row.addLayout(left_column, 1)
        middle_row.addLayout(right_column, 1)
        main_layout.addLayout(middle_row)
        
        # Conditional row for Single mode (Resume Selected + Output Preview)
        self.single_mode_row = QHBoxLayout()
        
        # Resume Selected (Left, Single mode only)
        resume_selected_group = QGroupBox("Resume Selected")
        resume_selected_layout = QVBoxLayout()
        self.resume_selected_label = QLabel("No resume selected")
        self.resume_selected_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.resume_selected_label.setMinimumHeight(100)  # Reduced for mobile responsiveness
        self.resume_selected_label.setStyleSheet("border: 1px solid #d1d5db; background-color: white; color: #9ca3af; padding: 8px;")
        resume_selected_layout.addWidget(self.resume_selected_label)
        resume_selected_group.setLayout(resume_selected_layout)
        self.single_mode_row.addWidget(resume_selected_group, 1)
        
        # Output Preview (Right, Single mode only)
        output_preview_group = QGroupBox("Output Preview")
        output_preview_layout = QVBoxLayout()
        self.output_preview_label = QLabel("Select a resume to preview")
        self.output_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.output_preview_label.setMinimumHeight(100)  # Reduced for mobile responsiveness
        self.output_preview_label.setStyleSheet("border: 1px solid #d1d5db; background-color: white; color: #9ca3af;")
        output_preview_layout.addWidget(self.output_preview_label)
        output_preview_group.setLayout(output_preview_layout)
        self.single_mode_row.addWidget(output_preview_group, 1)
        
        # Add conditional row to main layout (initially visible for Single mode)
        main_layout.addLayout(self.single_mode_row)
        
        # Upload and Process Button (Full Width)
        upload_layout = QHBoxLayout()
        self.upload_btn = QPushButton("Upload and Process")
        self.upload_btn.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.upload_btn.setMinimumHeight(40)
        self.upload_btn.clicked.connect(self.upload_files)
        upload_layout.addWidget(self.upload_btn)
        main_layout.addLayout(upload_layout)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)
        
        # Status/Output (Full Width)
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout()
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setMinimumHeight(80)  # Reduced for mobile responsiveness
        # Removed setMaximumHeight to allow resizing
        self.status_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        status_layout.addWidget(self.status_text)
        status_group.setLayout(status_layout)
        main_layout.addWidget(status_group)
        
        # Download Button (Full Width)
        download_layout = QHBoxLayout()
        self.download_btn = QPushButton("Download ZIP")
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self.download_results)
        download_layout.addWidget(self.download_btn)
        main_layout.addLayout(download_layout)
        
        # Add stretch at the end to ensure proper spacing and resizability
        main_layout.addStretch()
        
        # Update mode visibility
        self.on_mode_changed()
    
    def create_menu_bar(self):
        """Create menu bar with tools and info options"""
        menubar = self.menuBar()
        
        # Tools menu
        tools_menu = menubar.addMenu("Tools")
        
        refresh_action = tools_menu.addAction("Refresh API Connection")
        refresh_action.triggered.connect(self.refresh_api_connection)
        
        tools_menu.addSeparator()
        
        template_action = tools_menu.addAction("View Raw Template Configuration")
        template_action.triggered.connect(self.view_template)
        
        list_templates_action = tools_menu.addAction("List All Templates")
        list_templates_action.triggered.connect(self.list_templates)
        
        tools_menu.addSeparator()
        
        security_action = tools_menu.addAction("View Security Checklist")
        security_action.triggered.connect(self.view_security_checklist)
        
        metrics_action = tools_menu.addAction("View Performance Metrics")
        metrics_action.triggered.connect(self.view_metrics)
    
    def check_api_connection(self):
        """Check if API is available"""
        if self.api_client.health_check():
            self.status_label.setText("✓ Connected to API")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            self.load_templates()
        else:
            self.status_label.setText("✗ Cannot connect to API (is it running?)")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            self.upload_btn.setEnabled(False)
    
    def refresh_api_connection(self):
        """Refresh/reconnect to the API - checks connection and starts backend if needed"""
        self.log_status("Refreshing API connection...")
        
        # Update status to show we're checking
        self.status_label.setText("Checking connection...")
        self.status_label.setStyleSheet("color: orange; font-weight: bold;")
        
        # First, check if API is already running
        if self.api_client.health_check():
            self.log_status("✓ API is already running and accessible")
            self.status_label.setText("✓ Connected to API")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            self.load_templates()
            self.upload_btn.setEnabled(True)
            return
        
        # API is not responding, try to start the backend
        self.log_status("API not responding, attempting to start backend server...")
        self.start_backend_server()
    
    def load_templates(self):
        """Load templates from API and update UI"""
        try:
            response = self.api_client.list_templates()
            self.templates = response.get("templates", [])
            active_template_id = response.get("active_template_id")
            
            # Update template display if we have an active template
            if active_template_id:
                active_template = next((t for t in self.templates if t.get("template_id") == active_template_id), None)
                if active_template:
                    # Only update if we don't have a manually selected template
                    if not self.current_template_id or self.current_template_id == active_template_id:
                        self.current_template_id = active_template_id
                        self.current_template_name = active_template.get("name", active_template_id)
                        self.template_display.setText(self.current_template_name)
            
            # Always update template preview to show last used/selected/uploaded
            self.update_template_preview()
            
            # Update lock checkbox state based on current template
            self.update_lock_checkbox_state()
            
            self.log_status(f"Loaded {len(self.templates)} template(s)")
        except Exception as e:
            self.log_status(f"⚠ Could not load templates: {str(e)}")
            # Still try to update preview in case we have a cached template
            self.update_template_preview()
    
    def on_mode_changed(self):
        """Handle mode change (Single/Multiple)"""
        mode = self.mode_combo.currentText()
        self.single_mode = (mode == "Single")
        
        # Show/hide single mode sections
        for i in range(self.single_mode_row.count()):
            widget = self.single_mode_row.itemAt(i).widget()
            if widget:
                widget.setVisible(self.single_mode)
        
        # Update file selection behavior
        if self.single_mode and self.selected_files:
            # In single mode, only allow one file
            if len(self.selected_files) > 1:
                self.selected_files = [self.selected_files[0]]
                self.update_file_list()
                self.log_status("Single mode: Only first file kept")
        
        # Update resume selected display
        self.update_resume_selected()
    
    def on_format_changed(self):
        """Handle output format change"""
        format_text = self.format_combo.currentText()
        self.log_status(f"Output format changed to: {format_text}")
        # Could update preview here if needed
    
    def select_files(self):
        """Open file dialog to select resume files (DOC, DOCX, DOTX, PDF, and TXT allowed)"""
        try:
            # File filter: Allow .doc, .docx, .dotx, .pdf, and .txt files
            file_filter = "Resume Files (*.doc *.docx *.dotx *.pdf *.txt);;Word Documents (*.doc *.docx *.dotx);;PDF Files (*.pdf);;TXT Files (*.txt);;All Files (*.*)"
            
            if self.single_mode:
                # Single file selection
                file, _ = QFileDialog.getOpenFileName(
                    self,
                    "Select Resume File",
                    "",
                    file_filter
                )
                if file:
                    self.selected_files = [Path(file)]
                    self.update_file_list()
                    self.log_status(f"Selected file: {Path(file).name}")
                else:
                    self.log_status("File selection cancelled")
            else:
                # Multiple file selection
                files, _ = QFileDialog.getOpenFileNames(
                    self,
                    "Select Resume Files",
                    "",
                    file_filter
                )
                if files:
                    self.selected_files = [Path(f) for f in files]
                    self.update_file_list()
                    self.log_status(f"Selected {len(self.selected_files)} file(s)")
                else:
                    self.log_status("File selection cancelled")
        except Exception as e:
            error_msg = f"Error selecting files: {str(e)}"
            self.log_status(f"✗ {error_msg}")
            QMessageBox.critical(self, "Error", error_msg)
    
    def update_file_list(self):
        """Update the file list widget"""
        self.file_list.clear()
        for file_path in self.selected_files:
            item = QListWidgetItem(file_path.name)
            self.file_list.addItem(item)
        
        # Update resume selected section
        self.update_resume_selected()
    
    def update_resume_selected(self):
        """Update the Resume Selected section with file metadata"""
        if not self.single_mode:
            return
        
        if not self.selected_files:
            self.resume_selected_label.setText("No resume selected")
            self.resume_selected_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.output_preview_label.setText("Select a resume to preview")
            return
        
        file_path = self.selected_files[0]
        try:
            file_size = file_path.stat().st_size
            file_size_mb = file_size / (1024 * 1024)
            
            metadata = f"<b>File:</b> {file_path.name}<br>"
            metadata += f"<b>Size:</b> {file_size_mb:.2f} MB<br>"
            metadata += f"<b>Path:</b> {str(file_path.parent)}<br>"
            metadata += f"<b>Type:</b> {file_path.suffix.upper()}"
            
            self.resume_selected_label.setText(metadata)
            self.resume_selected_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            self.output_preview_label.setText(f"Preview will appear here after processing\nFormat: {self.format_combo.currentText()}")
        except Exception as e:
            self.resume_selected_label.setText(f"Error reading file: {str(e)}")
            self.resume_selected_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    
    def clear_files(self):
        """Clear selected files"""
        self.selected_files = []
        self.file_list.clear()
        self.log_status("Files cleared")
    
    def upload_files(self):
        """Upload and process selected files"""
        if not self.selected_files:
            QMessageBox.warning(self, "No Files", "Please select at least one file to upload.")
            return
        
        # Validate files exist and have allowed extensions (.doc, .docx, .dotx, .pdf, .txt)
        allowed_extensions = {'.doc', '.docx', '.dotx', '.pdf', '.txt'}
        valid_files = []
        invalid_files = []
        
        for f in self.selected_files:
            if not f.exists():
                invalid_files.append(f"{f.name} (file does not exist)")
            elif f.suffix.lower() not in allowed_extensions:
                invalid_files.append(f"{f.name} (only .doc, .docx, .dotx, .pdf, and .txt files are allowed)")
            else:
                valid_files.append(f)
        
        if invalid_files:
            QMessageBox.warning(
                self, 
                "Invalid Files", 
                "Some files are invalid:\n" + "\n".join(invalid_files)
            )
        
        if not valid_files:
            QMessageBox.warning(self, "No Valid Files", "No valid files to upload. Only .doc, .docx, .dotx, .pdf, and .txt files are allowed.")
            return
        
        # Disable UI during upload
        self.upload_btn.setEnabled(False)
        self.select_files_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        self.download_btn.setEnabled(False)
        
        self.log_status(f"Uploading {len(valid_files)} file(s)...")
        
        # Get output format
        output_format = self.format_combo.currentText().lower()
        
        # Get selected template ID (None means use active template)
        template_id = self.current_template_id
        if template_id:
            self.log_status(f"Using template: {self.current_template_name or template_id}")
        else:
            self.log_status("Using active template (default)")
        
        # Start upload in background thread
        self.upload_worker = UploadWorker(self.api_client, valid_files, output_format, template_id)
        self.upload_worker.finished.connect(self.upload_finished)
        self.upload_worker.error.connect(self.upload_error)
        self.upload_worker.start()
    
    def upload_finished(self, result: dict):
        """Handle successful upload"""
        self.progress_bar.setVisible(False)
        self.upload_btn.setEnabled(True)
        self.select_files_btn.setEnabled(True)
        
        self.current_job_id = result.get("job_id")
        self.last_upload_result = result
        status = result.get("status", "unknown")
        total = result.get("total_files", 0)
        successful = result.get("successful_files", 0)
        failed = result.get("failed_files", 0)
        
        self.log_status(f"✓ Upload complete!")
        self.log_status(f"Status: {status}")
        self.log_status(f"Total: {total}, Successful: {successful}, Failed: {failed}")
        
        # Show file details
        files = result.get("files", [])
        for file_info in files:
            file_status = file_info.get("status", "unknown")
            filename = file_info.get("filename", "unknown")
            if file_status == "success":
                self.log_status(f"  ✓ {Path(filename).name}")
            else:
                error = file_info.get("error", "Unknown error")
                self.log_status(f"  ✗ {Path(filename).name}: {error}")
        
        # Enable download if job completed
        if status in ["completed", "partial_success"] and self.current_job_id:
            self.download_btn.setEnabled(True)
            self.log_status("Ready to download!")
            
            # Update output preview for Single mode
            if self.single_mode:
                self.update_output_preview(result)
        else:
            self.log_status("Processing failed or incomplete.")
    
    def upload_error(self, error_message: str):
        """Handle upload error"""
        self.progress_bar.setVisible(False)
        self.upload_btn.setEnabled(True)
        self.select_files_btn.setEnabled(True)
        
        self.log_status(f"✗ Error: {error_message}")
        QMessageBox.critical(self, "Upload Error", f"Failed to upload files:\n{error_message}")
    
    def download_results(self):
        """Download the batch output ZIP"""
        if not self.current_job_id:
            QMessageBox.warning(self, "No Job", "No job ID available for download.")
            return
        
        try:
            # Ensure window is active/visible for dialog
            self.raise_()
            self.activateWindow()
            
            # Choose save location
            default_filename = f"resumes_{self.current_job_id}.zip"
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save ZIP File",
                default_filename,
                "ZIP Files (*.zip);;All Files (*.*)"
            )
            
            if not file_path:
                self.log_status("Download cancelled by user")
                return
            
            if file_path:
                self.log_status(f"Downloading to {Path(file_path).name}...")
                self.download_btn.setEnabled(False)
                
                try:
                    success = self.api_client.download_batch(self.current_job_id, Path(file_path))
                    
                    if success:
                        self.log_status(f"✓ Download complete: {Path(file_path).name}")
                        QMessageBox.information(self, "Download Complete", f"File saved to:\n{file_path}")
                    else:
                        self.log_status("✗ Download failed")
                        QMessageBox.critical(self, "Download Error", "Failed to download the ZIP file.")
                except Exception as e:
                    error_msg = f"Error during download: {str(e)}"
                    self.log_status(f"✗ {error_msg}")
                    QMessageBox.critical(self, "Download Error", error_msg)
                finally:
                    self.download_btn.setEnabled(True)
        except Exception as e:
            error_msg = f"Error opening save dialog: {str(e)}"
            self.log_status(f"✗ {error_msg}")
            QMessageBox.critical(self, "Error", error_msg)
    
    def view_template(self):
        """View current template configuration"""
        try:
            template = self.api_client.get_template()
            self.show_json_dialog("Template Configuration", template)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to get template:\n{str(e)}")
    
    def list_templates(self):
        """List all available templates in a dialog"""
        try:
            response = self.api_client.list_templates()
            templates = response.get("templates", [])
            
            if not templates:
                QMessageBox.information(self, "No Templates", "No templates available.")
                return
            
            # Create a dialog to list templates
            dialog = QDialog(self)
            dialog.setWindowTitle("All Templates")
            dialog.setMinimumSize(400, 300)
            
            layout = QVBoxLayout()
            dialog.setLayout(layout)
            
            layout.addWidget(QLabel("Available templates:"))
            
            template_list = QListWidget()
            for template in templates:
                template_id = template.get("template_id")
                name = template.get("name", template_id)
                
                # Only show the template name (no [Locked] or (Default) suffix)
                display_text = name
                
                item = QListWidgetItem(display_text)
                item.setData(Qt.ItemDataRole.UserRole, template_id)
                template_list.addItem(item)
            
            layout.addWidget(template_list)
            
            button_layout = QHBoxLayout()
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(dialog.accept)
            button_layout.addWidget(close_btn)
            layout.addLayout(button_layout)
            
            dialog.exec()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to list templates:\n{str(e)}")
    
    def view_security_checklist(self):
        """View security compliance checklist"""
        try:
            checklist = self.api_client.get_security_checklist()
            self.show_json_dialog("Security Checklist", checklist)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to get security checklist:\n{str(e)}")
    
    def view_metrics(self):
        """View performance metrics"""
        try:
            metrics = self.api_client.get_metrics()
            self.show_json_dialog("Performance Metrics", metrics)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to get metrics:\n{str(e)}")
    
    def upload_template(self):
        """Upload a template file"""
        file, _ = QFileDialog.getOpenFileName(
            self,
            "Select Template File",
            "",
            "Template Files (*.doc *.docx *.dotx *.pdf *.txt *.json);;Word Documents (*.doc *.docx *.dotx);;PDF Files (*.pdf);;Text Files (*.txt);;JSON Files (*.json);;All Files (*.*)"
        )
        
        if not file:
            return
        
        file_path = Path(file)
        
        # Ask for optional template name
        name, ok = QInputDialog.getText(
            self,
            "Template Name",
            "Enter a name for this template (optional):",
            text=file_path.stem
        )
        
        template_name = name if ok and name.strip() else None
        
        try:
            self.log_status(f"Uploading template: {file_path.name}...")
            result = self.api_client.upload_template(file_path, name=template_name)
            
            template_id = result.get("template_id")
            self.current_template_id = template_id
            self.current_template_name = result.get("template", {}).get("name") or template_name or file_path.stem
            self.template_display.setText(self.current_template_name)
            
            # Reload templates list
            self.load_templates()
            
            # Update lock checkbox - templates are uploaded unlocked by default
            self.update_lock_checkbox_state()
            
            self.log_status(f"✓ Template uploaded successfully: {self.current_template_name}")
            QMessageBox.information(self, "Success", f"Template uploaded successfully!\nTemplate ID: {template_id}")
        except Exception as e:
            error_msg = str(e)
            self.log_status(f"✗ Failed to upload template: {error_msg}")
            QMessageBox.critical(self, "Error", f"Failed to upload template:\n{error_msg}")
    
    def select_template(self):
        """Select a template from the list"""
        # Try to load templates if not already loaded or if list is empty
        if not self.templates:
            try:
                self.load_templates()
            except Exception as e:
                self.log_status(f"⚠ Could not load templates: {str(e)}")
        
        # Check again after attempting to load
        if not self.templates:
            QMessageBox.warning(
                self, 
                "No Templates", 
                "No templates available. Please ensure the API is connected and upload a template first.\n\nTip: Use Tools → Refresh API Connection to reconnect."
            )
            return
        
        # Create a dialog to select template
        dialog = QDialog(self)
        dialog.setWindowTitle("Select Template")
        dialog.setMinimumSize(400, 300)
        
        layout = QVBoxLayout()
        dialog.setLayout(layout)
        
        layout.addWidget(QLabel("Select a template:"))
        
        template_list = QListWidget()
        for template in self.templates:
            template_id = template.get("template_id")
            name = template.get("name", template_id)
            
            # Only show the template name (no [Locked] or (Default) suffix)
            display_text = name
            
            item = QListWidgetItem(display_text)
            item.setData(Qt.ItemDataRole.UserRole, template_id)
            template_list.addItem(item)
        
        layout.addWidget(template_list)
        
        button_layout = QHBoxLayout()
        select_btn = QPushButton("Select")
        cancel_btn = QPushButton("Cancel")
        
        def on_select():
            selected_items = template_list.selectedItems()
            if selected_items:
                template_id = selected_items[0].data(Qt.ItemDataRole.UserRole)
                self.set_selected_template(template_id)
                dialog.accept()
        
        select_btn.clicked.connect(on_select)
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(select_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        dialog.exec()
    
    def set_selected_template(self, template_id: str):
        """Set the selected template and update UI"""
        try:
            # Set as active template
            result = self.api_client.set_active_template(template_id)
            self.current_template_id = template_id
            
            # Find template in list
            template = next((t for t in self.templates if t.get("template_id") == template_id), None)
            if template:
                self.current_template_name = template.get("name", template_id)
                self.template_display.setText(self.current_template_name)
                self.update_template_preview()
                
                self.log_status(f"✓ Template selected: {self.current_template_name}")
                
                # Reload templates to update active status
                self.load_templates()
                
                # Update lock checkbox state after reload (to reflect stored lock field from API)
                self.update_lock_checkbox_state()
            else:
                self.log_status(f"Template {template_id} selected")
        except Exception as e:
            error_msg = str(e)
            self.log_status(f"✗ Failed to select template: {error_msg}")
            QMessageBox.critical(self, "Error", f"Failed to select template:\n{error_msg}")
    
    def download_template(self):
        """Download the currently selected template's original file"""
        if not self.current_template_id:
            QMessageBox.warning(self, "No Template", "No template selected to download.")
            return
        
        # Find template to get filename info
        template = next((t for t in self.templates if t.get("template_id") == self.current_template_id), None)
        if not template:
            QMessageBox.warning(self, "Template Not Found", "Template information not available.")
            return
        
        # Check if template has an original file
        original_filename = template.get("original_filename")
        if not original_filename:
            QMessageBox.information(
                self,
                "No Original File",
                f"This template ({template.get('name', self.current_template_id)}) doesn't have an original file to download.\n\n"
                "The default template and some imported templates may not have original files available."
            )
            self.log_status(f"⚠ Template '{template.get('name', self.current_template_id)}' has no original file to download")
            return
        
        # Get original filename
        original_filename = template.get("original_filename")
        if not original_filename:
            QMessageBox.information(
                self,
                "No Original File",
                f"This template ({template.get('name', self.current_template_id)}) doesn't have an original file to download.\n\n"
                "The default template and some imported templates may not have original files available."
            )
            self.log_status(f"⚠ Template '{template.get('name', self.current_template_id)}' has no original file to download")
            return
        
        try:
            # Ensure window is active/visible for dialog
            self.raise_()
            self.activateWindow()
            
            # Choose save location
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Template File",
                original_filename,
                f"Template Files (*{Path(original_filename).suffix});;All Files (*.*)"
            )
            
            if not file_path:
                self.log_status("Template download cancelled by user")
                return
            
            try:
                self.log_status(f"Downloading template: {self.current_template_name}...")
                success = self.api_client.download_template_original(
                    self.current_template_id,
                    Path(file_path)
                )
                
                if success:
                    self.log_status(f"✓ Template downloaded: {Path(file_path).name}")
                    QMessageBox.information(
                        self,
                        "Success",
                        f"Template downloaded successfully!\nSaved to: {file_path}"
                    )
                else:
                    self.log_status(f"✗ Failed to download template")
                    QMessageBox.critical(
                        self,
                        "Error",
                        "Failed to download template. The original file may not be available."
                    )
            except Exception as e:
                error_msg = str(e)
                self.log_status(f"✗ Failed to download template: {error_msg}")
                QMessageBox.critical(self, "Error", f"Failed to download template:\n{error_msg}")
        except Exception as e:
            error_msg = f"Error opening save dialog: {str(e)}"
            self.log_status(f"✗ {error_msg}")
            QMessageBox.critical(self, "Error", error_msg)
    
    def delete_template(self):
        """Delete the currently selected template"""
        if not self.current_template_id:
            QMessageBox.warning(self, "No Template", "No template selected to delete.")
            return
        
        # Find template to check if it's default or locked
        template = next((t for t in self.templates if t.get("template_id") == self.current_template_id), None)
        if template and template.get("is_default", False):
            QMessageBox.warning(self, "Cannot Delete", "Cannot delete the default template.")
            return
        
        if template and template.get("locked", False):
            QMessageBox.warning(self, "Cannot Delete", "Cannot delete a locked template. Unlock it first to delete.")
            return
        
        # Confirm deletion
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete template:\n{self.current_template_name}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.api_client.delete_template(self.current_template_id)
                self.log_status(f"✓ Template deleted: {self.current_template_name}")
                
                # Clear selection
                self.current_template_id = None
                self.current_template_name = None
                self.template_display.clear()
                self.template_preview_label.setText("No template to preview")
                self.lock_template_checkbox.setChecked(False)
                self.lock_template_checkbox.setEnabled(False)
                
                # Reload templates
                self.load_templates()
                
                QMessageBox.information(self, "Success", "Template deleted successfully.")
            except Exception as e:
                error_msg = str(e)
                self.log_status(f"✗ Failed to delete template: {error_msg}")
                QMessageBox.critical(self, "Error", f"Failed to delete template:\n{error_msg}")
    
    def update_template_preview(self):
        """Update the template preview display - shows last used, selected, or uploaded template"""
        if not self.current_template_id:
            # Try to load active template from API
            try:
                response = self.api_client.list_templates()
                active_template_id = response.get("active_template_id")
                if active_template_id:
                    template = next((t for t in response.get("templates", []) if t.get("template_id") == active_template_id), None)
                    if template:
                        self.current_template_id = active_template_id
                        self.current_template_name = template.get("name", active_template_id)
            except Exception:
                pass
        
        if not self.current_template_id:
            self.template_preview_label.setText("No template to preview")
            return
        
        # Display template info
        template = next((t for t in self.templates if t.get("template_id") == self.current_template_id), None)
        if template:
            preview_text = f"📄 {self.current_template_name}\n"
            preview_text += f"Type: {template.get('original_file_type', 'N/A')}\n"
            created_date = template.get('created_at', '')
            if created_date:
                preview_text += f"Created: {created_date[:10]}"
            else:
                preview_text += "Created: N/A"
            self.template_preview_label.setText(preview_text)
        else:
            self.template_preview_label.setText(f"Template: {self.current_template_name or self.current_template_id}")
    
    def update_lock_checkbox_state(self):
        """Update the lock checkbox state based on the current template's lock status"""
        if not self.current_template_id:
            self.lock_template_checkbox.setChecked(False)
            self.lock_template_checkbox.setEnabled(False)
            return
        
        # Find template in list
        template = next((t for t in self.templates if t.get("template_id") == self.current_template_id), None)
        if template:
            is_locked = template.get("locked", False)
            self.lock_template_checkbox.setChecked(is_locked)
            self.lock_template_checkbox.setEnabled(True)
        else:
            self.lock_template_checkbox.setChecked(False)
            self.lock_template_checkbox.setEnabled(False)
    
    def on_lock_template_changed(self, state):
        """Handle lock checkbox state change"""
        if not self.current_template_id:
            return
        
        # Get new lock state (Qt.CheckState.Checked = 2, Unchecked = 0)
        is_locked = (state == Qt.CheckState.Checked.value)
        
        # Find template to verify current state
        template = next((t for t in self.templates if t.get("template_id") == self.current_template_id), None)
        if template:
            current_locked = template.get("locked", False)
            
            if is_locked != current_locked:
                # Update template lock status via API
                try:
                    action = "locked" if is_locked else "unlocked"
                    self.log_status(f"Updating template lock status to {action}...")
                    
                    result = self.api_client.update_template(
                        self.current_template_id,
                        locked=is_locked
                    )
                    
                    # Update local template data
                    template["locked"] = is_locked
                    
                    # Reload templates to get updated state
                    self.load_templates()
                    
                    self.log_status(f"✓ Template {action} successfully")
                except Exception as e:
                    error_msg = str(e)
                    self.log_status(f"✗ Failed to update template lock: {error_msg}")
                    # Revert checkbox to previous state
                    self.lock_template_checkbox.blockSignals(True)
                    self.lock_template_checkbox.setChecked(current_locked)
                    self.lock_template_checkbox.blockSignals(False)
                    QMessageBox.warning(self, "Update Failed", f"Failed to update template lock status:\n{error_msg}")
    
    def update_output_preview(self, result: dict):
        """Update the Output Preview with the formatted result for Single mode"""
        if not self.single_mode:
            return
        
        output_format = self.format_combo.currentText().lower()
        files = result.get("files", [])
        
        # Find first successful file
        successful_file = next((f for f in files if f.get("status") == "success"), None)
        
        if not successful_file or not self.current_job_id:
            self.output_preview_label.setText("No output available")
            return
        
        # For Single mode, download and preview the first file
        try:
            # Download ZIP to temp location
            with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp_zip:
                temp_zip_path = Path(tmp_zip.name)
            
            self.log_status("Downloading output for preview...")
            success = self.api_client.download_batch(self.current_job_id, temp_zip_path)
            
            if not success:
                self.output_preview_label.setText("Failed to download output")
                return
            
            # Extract first file from ZIP
            try:
                with zipfile.ZipFile(temp_zip_path, 'r') as zip_ref:
                    file_list = zip_ref.namelist()
                    if not file_list:
                        self.output_preview_label.setText("No files in output")
                        temp_zip_path.unlink()
                        return
                    
                    # Get first file
                    first_file_name = file_list[0]
                    
                    # Extract to temp location
                    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(first_file_name).suffix) as tmp_file:
                        tmp_file.write(zip_ref.read(first_file_name))
                        temp_file_path = Path(tmp_file.name)
                    
                    # Display based on format
                    if output_format == "txt":
                        # For TXT, show actual content
                        try:
                            with open(temp_file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                            # Limit preview length
                            preview_content = content[:2000] if len(content) > 2000 else content
                            if len(content) > 2000:
                                preview_content += f"\n\n... ({len(content) - 2000} more characters)"
                            self.output_preview_label.setText(preview_content)
                            self.output_preview_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
                        except Exception as e:
                            self.output_preview_label.setText(f"TXT Preview\n\nFile: {Path(first_file_name).name}\n\n(Error reading content: {str(e)})")
                    else:
                        # For PDF/DOCX, show file info
                        file_size = temp_file_path.stat().st_size
                        file_size_kb = file_size / 1024
                        preview_text = f"✓ Output Generated\n\n"
                        preview_text += f"File: {Path(first_file_name).name}\n"
                        preview_text += f"Format: {output_format.upper()}\n"
                        preview_text += f"Size: {file_size_kb:.1f} KB\n\n"
                        preview_text += "Click 'Download ZIP' to save all files"
                        self.output_preview_label.setText(preview_text)
                        self.output_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    
                    # Clean up temp file
                    temp_file_path.unlink()
                    
            finally:
                # Clean up ZIP
                if temp_zip_path.exists():
                    temp_zip_path.unlink()
                    
        except Exception as e:
            error_msg = str(e)
            self.output_preview_label.setText(f"Preview Error:\n{error_msg}")
            self.output_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.log_status(f"⚠ Could not generate preview: {error_msg}")
    
    def show_json_dialog(self, title: str, data: dict):
        """Show a dialog with JSON data"""
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setMinimumSize(600, 400)
        
        layout = QVBoxLayout()
        dialog.setLayout(layout)
        
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setFont(QFont("Courier", 10))
        
        # Format JSON nicely
        formatted_json = json.dumps(data, indent=2)
        text_edit.setPlainText(formatted_json)
        
        layout.addWidget(text_edit)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        dialog.exec()

