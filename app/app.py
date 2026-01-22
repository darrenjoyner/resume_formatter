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
    QSizePolicy, QScrollArea, QCheckBox, QStackedWidget
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QEvent, QTimer, QUrl
from PyQt6.QtGui import QFont, QCloseEvent, QPixmap
try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtWebEngineCore import QWebEngineSettings
    WEBENGINE_AVAILABLE = True
except ImportError:
    WEBENGINE_AVAILABLE = False
    QWebEngineSettings = None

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
        self.current_preview_file_index: Optional[int] = None  # Index of file to preview in multiple mode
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
        # Make file list items clickable to preview selected file
        self.file_list.itemSelectionChanged.connect(self.on_file_list_selection_changed)
        file_layout.addWidget(self.file_list)
        
        file_group.setLayout(file_layout)
        # Set size policy to match Template Options - use Fixed vertical to ensure same height
        file_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        # Set fixed height to match Template Options (calculated: Upload ~40 + mgmt buttons ~40 + display ~50 + Delete ~40 + margins/spacing ~30 = ~200)
        file_group.setFixedHeight(200)
        left_column.addWidget(file_group)
        
        # Resume Selected (Left Column, below File Selection) - Visual preview like template preview
        resume_selected_group = QGroupBox("Resume Selected")
        resume_selected_layout = QVBoxLayout()
        
        # Use a QStackedWidget to switch between visual and text preview
        self.resume_preview_stack = QStackedWidget()
        
        # Text preview (fallback for TXT, or when WebEngine not available) - Index 0
        self.resume_preview_text = QTextEdit()
        self.resume_preview_text.setReadOnly(True)
        self.resume_preview_text.setMinimumHeight(200)
        self.resume_preview_text.setMaximumHeight(400)
        self.resume_preview_text.setStyleSheet("border: 1px solid #d1d5db; background-color: white; color: #333; font-family: 'Times New Roman', serif; font-size: 11pt; padding: 10px;")
        self.resume_preview_text.setPlaceholderText("No resume selected")
        self.resume_preview_stack.addWidget(self.resume_preview_text)
        
        # Visual preview (for PDF, converted DOCX) - Index 1
        if WEBENGINE_AVAILABLE:
            self.resume_preview_web = QWebEngineView()
            self.resume_preview_web.setMinimumHeight(200)
            self.resume_preview_web.setMaximumHeight(400)
            self.resume_preview_web.setStyleSheet("border: 1px solid #d1d5db;")
            # Enable PDF viewing in WebEngine
            if QWebEngineSettings is not None:
                try:
                    settings = self.resume_preview_web.settings()
                    settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
                    # PDF viewer is enabled by default in WebEngine, but ensure plugins are enabled
                except Exception as e:
                    self.log_status(f"Note: Could not set WebEngine settings: {e}")
            self.resume_preview_stack.addWidget(self.resume_preview_web)
        else:
            self.resume_preview_web = None
        
        # Show text preview by default (index 0)
        self.resume_preview_stack.setCurrentIndex(0)
        
        # Ensure the stack widget is visible
        self.resume_preview_stack.setVisible(True)
        resume_selected_layout.addWidget(self.resume_preview_stack)
        resume_selected_group.setLayout(resume_selected_layout)
        left_column.addWidget(resume_selected_group)
        
        # RIGHT COLUMN
        right_column = QVBoxLayout()
        
        # Template Options (Right Column)
        template_options_group = QGroupBox("Template Options")
        template_options_layout = QVBoxLayout()
        
        # Upload button (standalone row)
        upload_template_btn = QPushButton("Upload")
        upload_template_btn.clicked.connect(self.upload_template)
        template_options_layout.addWidget(upload_template_btn)
        
        # Management buttons row: Select, Download, and Lock checkbox
        mgmt_button_layout = QHBoxLayout()
        select_template_btn = QPushButton("Select")
        select_template_btn.clicked.connect(self.select_template)
        download_template_btn = QPushButton("Download")
        download_template_btn.clicked.connect(self.download_template)
        mgmt_button_layout.addWidget(select_template_btn)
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
        # Set size policy to match File Selection - use Fixed vertical to ensure same height
        template_options_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        # Set fixed height to match File Selection exactly
        template_options_group.setFixedHeight(200)
        right_column.addWidget(template_options_group)
        
        # Template Preview (Right Column, below Template Options)
        template_preview_group = QGroupBox("Template Preview")
        template_preview_layout = QVBoxLayout()
        
        # Use a QStackedWidget to switch between text and visual preview
        self.template_preview_stack = QStackedWidget()
        
        # Text preview (fallback for TXT, or when WebEngine not available) - Index 0
        self.template_preview_text = QTextEdit()
        self.template_preview_text.setReadOnly(True)
        self.template_preview_text.setMinimumHeight(200)
        self.template_preview_text.setMaximumHeight(400)
        self.template_preview_text.setStyleSheet("border: 1px solid #d1d5db; background-color: white; color: #333; font-family: 'Times New Roman', serif; font-size: 11pt; padding: 10px;")
        self.template_preview_text.setPlaceholderText("No template to preview")
        self.template_preview_stack.addWidget(self.template_preview_text)
        
        # Visual preview (for PDF, converted DOCX) - Index 1
        if WEBENGINE_AVAILABLE:
            self.template_preview_web = QWebEngineView()
            self.template_preview_web.setMinimumHeight(200)
            self.template_preview_web.setMaximumHeight(400)
            self.template_preview_web.setStyleSheet("border: 1px solid #d1d5db;")
            # Enable PDF viewing in WebEngine
            if QWebEngineSettings is not None:
                try:
                    settings = self.template_preview_web.settings()
                    settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
                except Exception as e:
                    self.log_status(f"Note: Could not set WebEngine settings: {e}")
            self.template_preview_stack.addWidget(self.template_preview_web)
        else:
            self.template_preview_web = None
        
        # Show text preview by default (index 0)
        self.template_preview_stack.setCurrentIndex(0)
        template_preview_layout.addWidget(self.template_preview_stack)
        template_preview_group.setLayout(template_preview_layout)
        right_column.addWidget(template_preview_group)
        
        # Add columns to middle row
        middle_row.addLayout(left_column, 1)
        middle_row.addLayout(right_column, 1)
        main_layout.addLayout(middle_row)
        
        # Output Format (Full Width, above Output Preview)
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
        main_layout.addWidget(format_group)
        
        # Output Preview (Full Width, above Upload and Process)
        output_preview_group = QGroupBox("Output Preview")
        output_preview_layout = QVBoxLayout()
        self.output_preview_label = QLabel("Select a resume to preview")
        self.output_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.output_preview_label.setMinimumHeight(100)  # Reduced for mobile responsiveness
        self.output_preview_label.setStyleSheet("border: 1px solid #d1d5db; background-color: white; color: #9ca3af;")
        output_preview_layout.addWidget(self.output_preview_label)
        output_preview_group.setLayout(output_preview_layout)
        main_layout.addWidget(output_preview_group)
        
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
        
        # If in multiple mode and no file is selected for preview, select the first one
        if not self.single_mode and self.selected_files and self.current_preview_file_index is None:
            self.current_preview_file_index = 0
            if self.file_list.count() > 0:
                self.file_list.setCurrentRow(0)
        
        # Update preview when file list changes
        self.update_resume_selected()
    
    def on_file_list_selection_changed(self):
        """Handle file list item selection - update preview to show selected file"""
        if not self.single_mode and self.file_list.currentRow() >= 0:
            self.current_preview_file_index = self.file_list.currentRow()
            self.update_resume_selected()
    
    def update_resume_selected(self):
        """Update the Resume Selected section with visual preview (like template preview)"""
        # Check if widgets exist
        if not hasattr(self, 'resume_preview_text'):
            self.log_status("⚠ Resume preview widgets not initialized")
            return
        
        if not self.selected_files:
            # Show text preview by default
            if WEBENGINE_AVAILABLE and hasattr(self, 'resume_preview_web'):
                self.resume_preview_stack.setCurrentIndex(0)
            self.resume_preview_text.setPlainText("")
            self.resume_preview_text.setPlaceholderText("No resume selected")
            if hasattr(self, 'output_preview_label'):
                self.output_preview_label.setText("Select a resume to preview")
            return
        
        # Determine which file to preview
        if not self.single_mode and len(self.selected_files) > 1:
            # In multiple mode, preview the selected file from the list
            if self.current_preview_file_index is not None and 0 <= self.current_preview_file_index < len(self.selected_files):
                file_path = self.selected_files[self.current_preview_file_index]
            else:
                # No file selected in list, show first file by default
                file_path = self.selected_files[0]
                self.current_preview_file_index = 0
        else:
            # Single mode or only one file - preview first file
            file_path = self.selected_files[0]
            self.current_preview_file_index = 0
        self.log_status(f"Updating resume preview for: {file_path.name}")
        
        if not file_path.exists():
            # Switch to text widget
            if hasattr(self, 'resume_preview_stack'):
                self.resume_preview_stack.setCurrentIndex(0)
            self.resume_preview_text.setPlainText(f"File not found: {file_path.name}")
            return
        
        # Display based on file type - show visual preview when possible
        file_ext = file_path.suffix.lower()
        self.log_status(f"File type: {file_ext}")
        
        # Ensure preview stack is visible
        if hasattr(self, 'resume_preview_stack'):
            self.resume_preview_stack.setVisible(True)
            self.log_status("✓ Resume preview stack is visible")
            # Ensure we're showing the text widget by default (will switch to web if needed)
            self.resume_preview_stack.setCurrentIndex(0)
        
        try:
            if file_ext == '.pdf':
                # For PDF files, display visually FIRST (before showing text widget)
                self.log_status("Processing PDF file for visual preview...")
                # Verify file exists
                if not file_path.exists():
                    self.log_status(f"⚠ File does not exist: {file_path}")
                    self.resume_preview_stack.setCurrentIndex(0)
                    self._show_pdf_as_text(file_path)
                    return
                
                if WEBENGINE_AVAILABLE and self.resume_preview_web is not None:
                    try:
                        self.log_status("Switching to WebEngineView for PDF display...")
                        # Switch to web widget FIRST (index 1) to ensure it's visible
                        self.resume_preview_stack.setCurrentIndex(1)
                        # Force update to ensure widget is shown
                        self.resume_preview_stack.update()
                        self.resume_preview_stack.repaint()
                        # Ensure WebEngineView is visible and sized
                        self.resume_preview_web.setVisible(True)
                        self.resume_preview_web.update()
                        self.resume_preview_web.repaint()
                        # Now set the URL - QUrl.fromLocalFile handles special characters
                        file_url = QUrl.fromLocalFile(str(file_path.absolute()))
                        url_string = file_url.toString()
                        self.log_status(f"Loading PDF URL: {url_string[:150]}")
                        # Verify URL is valid
                        if not file_url.isValid():
                            raise ValueError(f"Invalid file URL: {url_string}")
                        self.resume_preview_web.setUrl(file_url)
                        # Force WebEngineView to update and repaint
                        self.resume_preview_web.update()
                        self.resume_preview_web.repaint()
                        self.log_status("✓ PDF URL set, waiting for WebEngine to load...")
                        if hasattr(self, 'output_preview_label'):
                            self.output_preview_label.setText(f"Preview will appear here after processing\nFormat: {self.format_combo.currentText()}")
                        self.log_status("✓ PDF visual preview initialized")
                        return
                    except Exception as e:
                        # Fallback to text extraction
                        error_msg = str(e)
                        self.log_status(f"⚠ PDF display error: {error_msg[:150]}, falling back to text")
                        # Switch back to text widget (index 0)
                        self.resume_preview_stack.setCurrentIndex(0)
                        self._show_pdf_as_text(file_path)
                else:
                    if not WEBENGINE_AVAILABLE:
                        self.log_status("⚠ WebEngine not available, using text preview")
                    elif self.resume_preview_web is None:
                        self.log_status("⚠ resume_preview_web widget not found, using text preview")
                    # Ensure text widget is shown (index 0)
                    self.resume_preview_stack.setCurrentIndex(0)
                    self._show_pdf_as_text(file_path)
            elif file_ext in ['.docx', '.dotx']:
                # For DOCX/DOTX, convert to PDF first for pixel-perfect visual preview
                self.log_status("Converting resume to PDF for visual preview...")
                pdf_path = None
                try:
                    pdf_path = self._convert_docx_to_pdf_for_preview(file_path, file_ext)
                    if pdf_path:
                        self.log_status(f"✓ PDF conversion successful: {pdf_path.name} ({pdf_path.stat().st_size} bytes)")
                    else:
                        self.log_status("⚠ PDF conversion returned None")
                except Exception as e:
                    error_msg = str(e)
                    error_type = type(e).__name__
                    self.log_status(f"⚠ PDF conversion error ({error_type}): {error_msg[:200]}")
                    pdf_path = None
                
                if pdf_path and WEBENGINE_AVAILABLE and self.resume_preview_web is not None:
                    try:
                        # Display PDF visually
                        self.log_status("Displaying PDF in visual preview...")
                        # Switch to web widget FIRST (index 1) to ensure it's visible
                        self.resume_preview_stack.setCurrentIndex(1)
                        # Force update to ensure widget is shown
                        self.resume_preview_stack.update()
                        # Now set the URL
                        file_url = QUrl.fromLocalFile(str(pdf_path.absolute()))
                        self.log_status(f"Loading PDF URL: {file_url.toString()[:100]}")
                        self.resume_preview_web.setUrl(file_url)
                        # Force WebEngineView to update
                        self.resume_preview_web.update()
                        self.log_status("✓ PDF URL set, waiting for WebEngine to load...")
                        if hasattr(self, 'output_preview_label'):
                            self.output_preview_label.setText(f"Preview will appear here after processing\nFormat: {self.format_combo.currentText()}")
                        self.log_status("✓ PDF preview displayed successfully")
                        return
                    except Exception as e:
                        # Fallback to text extraction
                        error_msg = str(e)
                        self.log_status(f"⚠ PDF display failed: {error_msg[:150]}, falling back to text")
                        # Switch back to text widget (index 0)
                        self.resume_preview_stack.setCurrentIndex(0)
                        self._show_docx_as_text(file_path, file_ext)
                else:
                    # Fallback to text extraction
                    if not pdf_path:
                        self.log_status("⚠ No PDF path available, using text preview")
                    elif not WEBENGINE_AVAILABLE:
                        self.log_status("⚠ WebEngine not available, using text preview")
                    elif self.resume_preview_web is None:
                        self.log_status("⚠ resume_preview_web widget not found, using text preview")
                    # Switch to text widget (index 0)
                    self.resume_preview_stack.setCurrentIndex(0)
                    self._show_docx_as_text(file_path, file_ext)
            elif file_ext == '.txt':
                # For TXT files, show the content
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    if not content.strip():
                        self.resume_preview_text.setPlainText("File is empty")
                        return
                    
                    # Limit preview to first 10000 characters
                    if len(content) > 10000:
                        content = content[:10000] + f"\n\n... ({len(content) - 10000} more characters)"
                    self.resume_preview_text.setPlainText(content)
                    self.output_preview_label.setText(f"Preview will appear here after processing\nFormat: {self.format_combo.currentText()}")
                except UnicodeDecodeError:
                    # Try different encodings
                    for encoding in ['latin-1', 'cp1252', 'iso-8859-1']:
                        try:
                            with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
                                content = f.read()
                            if len(content) > 10000:
                                content = content[:10000] + f"\n\n... ({len(content) - 10000} more characters)"
                            self.resume_preview_text.setPlainText(content)
                            self.output_preview_label.setText(f"Preview will appear here after processing\nFormat: {self.format_combo.currentText()}")
                            return
                        except:
                            continue
                    self.resume_preview_text.setPlainText("Could not decode file (encoding issue)")
                except Exception as e:
                    self.resume_preview_text.setPlainText(f"Error reading file: {str(e)}")
            else:
                # For unknown file types, show metadata
                try:
                    file_size = file_path.stat().st_size
                    file_size_mb = file_size / (1024 * 1024)
                    metadata = f"File: {file_path.name}\n"
                    metadata += f"Size: {file_size_mb:.2f} MB\n"
                    metadata += f"Type: {file_ext.upper()}\n\n"
                    metadata += "Preview not available for this file type."
                    self.resume_preview_text.setPlainText(metadata)
                except Exception as e:
                    self.resume_preview_text.setPlainText(f"Error reading file: {str(e)}")
        except Exception as e:
            error_msg = str(e)
            error_type = type(e).__name__
            self.log_status(f"⚠ Resume preview error ({error_type}): {error_msg[:200]}")
            import traceback
            import logging
            logging.error(f"Resume preview error: {traceback.format_exc()}")
            # Switch to text widget
            if hasattr(self, 'resume_preview_stack'):
                self.resume_preview_stack.setCurrentIndex(0)
            self.resume_preview_text.setPlainText(f"Error loading preview: {error_msg}")
    
    def clear_files(self):
        """Clear selected files"""
        self.selected_files = []
        self.current_preview_file_index = None
        self.file_list.clear()
        self.log_status("Files cleared")
        self.update_resume_selected()
    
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
        
        # If user cancelled the dialog, cancel the upload
        if not ok:
            self.log_status("Template upload cancelled")
            return
        
        # Use provided name or file stem, but not None
        template_name = name.strip() if name and name.strip() else file_path.stem
        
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
                self.template_preview_text.setPlainText("")
                self.template_preview_text.setPlaceholderText("No template to preview")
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
        """Update the template preview display - shows the actual template file content"""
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
            self.template_preview_text.setPlainText("")
            self.template_preview_text.setPlaceholderText("No template to preview")
            return
        
        # Find template in list
        template = next((t for t in self.templates if t.get("template_id") == self.current_template_id), None)
        if not template:
            self.template_preview_text.setPlainText("")
            self.template_preview_text.setPlaceholderText("Template not found")
            return
        
        # Check if template has an original file to preview
        original_filename = template.get("original_filename")
        if not original_filename:
            # No original file - show template metadata
            preview_text = f"📄 {self.current_template_name}\n\n"
            preview_text += f"Type: {template.get('original_file_type', 'N/A')}\n"
            created_date = template.get('created_at', '')
            if created_date:
                preview_text += f"Created: {created_date[:10]}"
            else:
                preview_text += "Created: N/A"
            preview_text += "\n\n(No original file available for preview)"
            self.template_preview_text.setPlainText(preview_text)
            return
        
        # Download and display the original template file
        try:
            self.template_preview_text.setPlainText("Loading template preview...")
            
            # Download template original file to temp location
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(original_filename).suffix) as tmp_file:
                temp_file_path = Path(tmp_file.name)
            
            success = self.api_client.download_template_original(self.current_template_id, temp_file_path)
            
            if not success:
                self.template_preview_text.setPlainText(f"Could not load template preview\n\nTemplate: {self.current_template_name}")
                return
            
            # Display based on file type - show visual preview when possible
            file_ext = Path(original_filename).suffix.lower()
            
            if file_ext == '.pdf':
                # For PDF files, display visually
                if WEBENGINE_AVAILABLE and self.template_preview_web is not None:
                    try:
                        # Verify file exists
                        if not temp_file_path.exists():
                            self.log_status(f"⚠ Template file does not exist: {temp_file_path}")
                            self.template_preview_stack.setCurrentIndex(0)
                            self._show_pdf_as_text(temp_file_path)
                            return
                        
                        # Switch to web widget FIRST (index 1) to ensure it's visible
                        self.template_preview_stack.setCurrentIndex(1)
                        # Force update to ensure widget is shown
                        self.template_preview_stack.update()
                        self.template_preview_stack.repaint()
                        # Ensure WebEngineView is visible and sized
                        self.template_preview_web.setVisible(True)
                        self.template_preview_web.update()
                        self.template_preview_web.repaint()
                        # Now set the URL
                        file_url = QUrl.fromLocalFile(str(temp_file_path.absolute()))
                        url_string = file_url.toString()
                        self.log_status(f"Loading template PDF URL: {url_string[:150]}")
                        # Verify URL is valid
                        if not file_url.isValid():
                            raise ValueError(f"Invalid file URL: {url_string}")
                        self.template_preview_web.setUrl(file_url)
                        # Force WebEngineView to update and repaint
                        self.template_preview_web.update()
                        self.template_preview_web.repaint()
                        self.log_status("✓ Template PDF URL set, waiting for WebEngine to load...")
                        # Keep temp file for preview (will be cleaned up on next preview)
                        return
                    except Exception as e:
                        # Fallback to text extraction
                        error_msg = str(e)
                        self.log_status(f"⚠ Template PDF display error: {error_msg[:150]}, falling back to text")
                        # Switch back to text widget (index 0)
                        self.template_preview_stack.setCurrentIndex(0)
                        self._show_pdf_as_text(temp_file_path)
                else:
                    if not WEBENGINE_AVAILABLE:
                        self.log_status("⚠ WebEngine not available, using text preview")
                    elif self.template_preview_web is None:
                        self.log_status("⚠ template_preview_web widget not found, using text preview")
                    # Ensure text widget is shown (index 0)
                    self.template_preview_stack.setCurrentIndex(0)
                    self._show_pdf_as_text(temp_file_path)
            elif file_ext in ['.docx', '.dotx']:
                # For DOCX/DOTX, convert to PDF first for pixel-perfect visual preview
                # PDF preserves exact visual appearance including logos, images, and formatting
                self.log_status("Converting template to PDF for visual preview...")
                pdf_path = None
                try:
                    pdf_path = self._convert_docx_to_pdf_for_preview(temp_file_path, file_ext)
                except Exception as e:
                    error_msg = str(e)
                    error_type = type(e).__name__
                    # Show detailed error in status
                    full_error = f"⚠ PDF conversion failed ({error_type}): {error_msg[:250]}"
                    self.log_status(full_error)
                    # Also log to console for debugging
                    import logging
                    logging.error(f"PDF conversion error: {error_type} - {error_msg}")
                    pdf_path = None
                
                if pdf_path and WEBENGINE_AVAILABLE and self.template_preview_web is not None:
                    try:
                        self.log_status("✓ PDF conversion successful, displaying visual preview...")
                        # Switch to web widget FIRST (index 1) to ensure it's visible
                        self.template_preview_stack.setCurrentIndex(1)
                        # Force update to ensure widget is shown
                        self.template_preview_stack.update()
                        self.template_preview_stack.repaint()
                        # Ensure WebEngineView is visible and sized
                        self.template_preview_web.setVisible(True)
                        self.template_preview_web.update()
                        self.template_preview_web.repaint()
                        # Now set the URL
                        file_url = QUrl.fromLocalFile(str(pdf_path.absolute()))
                        url_string = file_url.toString()
                        self.log_status(f"Loading template PDF URL: {url_string[:150]}")
                        # Verify URL is valid
                        if not file_url.isValid():
                            raise ValueError(f"Invalid file URL: {url_string}")
                        self.template_preview_web.setUrl(file_url)
                        # Force WebEngineView to update and repaint
                        self.template_preview_web.update()
                        self.template_preview_web.repaint()
                        self.log_status("✓ Template PDF URL set, waiting for WebEngine to load...")
                        # Clean up original temp file, keep PDF for preview
                        if temp_file_path.exists():
                            temp_file_path.unlink()
                        return
                    except Exception as e:
                        # If PDF display fails, try HTML conversion as fallback
                        error_msg = str(e)
                        self.log_status(f"⚠ Template PDF display failed: {error_msg[:150]}, trying HTML conversion...")
                        # Switch back to text widget (index 0)
                        self.template_preview_stack.setCurrentIndex(0)
                        pass
                elif not pdf_path:
                    self.log_status("⚠ PDF conversion failed, trying HTML conversion...")
                elif not WEBENGINE_AVAILABLE:
                    self.log_status("⚠ WebEngine not available (PyQt6-WebEngine import failed), using text preview...")
                    # Log why WebEngine is not available for debugging
                    import logging
                    try:
                        from PyQt6.QtWebEngineWidgets import QWebEngineView
                        logging.warning("WebEngine import works in runtime check but WEBENGINE_AVAILABLE is False")
                    except ImportError as ie:
                        logging.warning(f"WebEngine import failed at runtime: {ie}")
                elif not hasattr(self, 'template_preview_web'):
                    self.log_status("⚠ template_preview_web widget not available, using text preview...")
                
                # Fallback: Try HTML conversion (may not preserve exact appearance)
                html_path = self._convert_docx_to_html_for_preview(temp_file_path, file_ext)
                if html_path and WEBENGINE_AVAILABLE and self.template_preview_web is not None:
                    try:
                        # Switch to web widget FIRST (index 1) to ensure it's visible
                        self.template_preview_stack.setCurrentIndex(1)
                        self.template_preview_stack.update()
                        self.template_preview_stack.repaint()
                        # Ensure WebEngineView is visible and sized
                        self.template_preview_web.setVisible(True)
                        self.template_preview_web.update()
                        self.template_preview_web.repaint()
                        # Now set the URL
                        file_url = QUrl.fromLocalFile(str(html_path.absolute()))
                        url_string = file_url.toString()
                        self.log_status(f"Loading template HTML URL: {url_string[:150]}")
                        # Verify URL is valid
                        if not file_url.isValid():
                            raise ValueError(f"Invalid file URL: {url_string}")
                        self.template_preview_web.setUrl(file_url)
                        # Force WebEngineView to update and repaint
                        self.template_preview_web.update()
                        self.template_preview_web.repaint()
                        self.log_status("✓ Template HTML URL set, waiting for WebEngine to load...")
                        # Clean up original temp file, keep HTML for preview
                        if temp_file_path.exists():
                            temp_file_path.unlink()
                        return
                    except Exception as e:
                        # Final fallback to text extraction
                        error_msg = str(e)
                        self.log_status(f"⚠ Template HTML display failed: {error_msg[:150]}, falling back to text")
                        # Switch back to text widget (index 0)
                        self.template_preview_stack.setCurrentIndex(0)
                        if html_path and html_path.exists():
                            html_path.unlink()
                        if pdf_path and pdf_path.exists():
                            pdf_path.unlink()
                        self._show_docx_as_text(temp_file_path, file_ext)
                else:
                    # Final fallback to text extraction
                    if not html_path:
                        self.log_status("⚠ HTML conversion failed, using text preview")
                    elif not WEBENGINE_AVAILABLE:
                        self.log_status("⚠ WebEngine not available, using text preview")
                    elif self.template_preview_web is None:
                        self.log_status("⚠ template_preview_web widget not found, using text preview")
                    # Switch to text widget (index 0)
                    self.template_preview_stack.setCurrentIndex(0)
                    if pdf_path and pdf_path.exists():
                        pdf_path.unlink()
                    self._show_docx_as_text(temp_file_path, file_ext)
            elif file_ext == '.txt':
                # For TXT files, show the content
                try:
                    with open(temp_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    if not content.strip():
                        self.template_preview_text.setPlainText("Template file is empty")
                        return
                    
                    # Limit preview to first 10000 characters for better preview
                    if len(content) > 10000:
                        content = content[:10000] + f"\n\n... ({len(content) - 10000} more characters)"
                    self.template_preview_text.setPlainText(content)
                except UnicodeDecodeError:
                    # Try different encodings
                    for encoding in ['latin-1', 'cp1252', 'iso-8859-1']:
                        try:
                            with open(temp_file_path, 'r', encoding=encoding, errors='ignore') as f:
                                content = f.read()
                            if len(content) > 10000:
                                content = content[:10000] + f"\n\n... ({len(content) - 10000} more characters)"
                            self.template_preview_text.setPlainText(content)
                            return
                        except:
                            continue
                    self.template_preview_text.setPlainText("Could not decode template file (encoding issue)")
                except Exception as e:
                    self.template_preview_text.setPlainText(f"Error reading template file: {str(e)}")
            
            elif file_ext == '.doc':
                # For old DOC format, try to extract text (limited support)
                try:
                    # Try using python-docx (might work for some .doc files)
                    from docx import Document
                    try:
                        doc = Document(temp_file_path)
                        content_parts = []
                        for para in doc.paragraphs[:100]:
                            if para.text.strip():
                                content_parts.append(para.text)
                        if content_parts:
                            preview_content = "\n\n".join(content_parts)
                            if len(preview_content) > 15000:
                                preview_content = preview_content[:15000] + f"\n\n... ({len(preview_content) - 15000} more characters)"
                            self.template_preview_text.setPlainText(preview_content)
                        else:
                            self.template_preview_text.setPlainText("DOC file format (old Word format) - limited preview support\n\nTemplate: " + self.current_template_name)
                    except:
                        self.template_preview_text.setPlainText("DOC file format (old Word format) - preview not available\n\nPlease convert to DOCX for better support\n\nTemplate: " + self.current_template_name)
                except ImportError:
                    self.template_preview_text.setPlainText("DOC preview requires python-docx library\n\nTemplate: " + self.current_template_name)
                except Exception as e:
                    self.template_preview_text.setPlainText(f"Error reading DOC file: {str(e)}\n\nTemplate: " + self.current_template_name)
            
            elif file_ext == '.pdf':
                # For PDF files, extract text from multiple pages
                try:
                    import PyPDF2
                    with open(temp_file_path, 'rb') as f:
                        pdf_reader = PyPDF2.PdfReader(f)
                        
                        if len(pdf_reader.pages) == 0:
                            self.template_preview_text.setPlainText("PDF file is empty")
                            return
                        
                        content_parts = []
                        # Extract text from first 3 pages for better preview
                        pages_to_extract = min(3, len(pdf_reader.pages))
                        
                        for page_num in range(pages_to_extract):
                            page = pdf_reader.pages[page_num]
                            page_text = page.extract_text()
                            if page_text.strip():
                                content_parts.append(page_text)
                        
                        if content_parts:
                            content = "\n\n--- Page Break ---\n\n".join(content_parts)
                            # Limit to first 10000 characters
                            if len(content) > 10000:
                                content = content[:10000] + f"\n\n... ({len(content) - 10000} more characters)"
                            if len(pdf_reader.pages) > pages_to_extract:
                                content += f"\n\n... ({len(pdf_reader.pages) - pages_to_extract} more pages)"
                            self.template_preview_text.setPlainText(content)
                        else:
                            # Try alternative PDF extraction
                            try:
                                import pdfplumber
                                with pdfplumber.open(temp_file_path) as pdf:
                                    text_parts = []
                                    for page in pdf.pages[:3]:
                                        page_text = page.extract_text()
                                        if page_text:
                                            text_parts.append(page_text)
                                    if text_parts:
                                        content = "\n\n--- Page Break ---\n\n".join(text_parts)
                                        if len(content) > 10000:
                                            content = content[:10000] + f"\n\n... ({len(content) - 10000} more characters)"
                                        self.template_preview_text.setPlainText(content)
                                    else:
                                        self.template_preview_text.setPlainText("PDF appears to be image-based or scanned\n\nTemplate: " + self.current_template_name)
                            except ImportError:
                                self.template_preview_text.setPlainText("PDF appears to be image-based or empty\n\nTemplate: " + self.current_template_name)
                            except Exception:
                                self.template_preview_text.setPlainText("PDF appears to be image-based or empty\n\nTemplate: " + self.current_template_name)
                except ImportError:
                    self.template_preview_text.setPlainText("PDF preview requires PyPDF2 library\n\nTemplate: " + self.current_template_name)
                except Exception as e:
                    self.template_preview_text.setPlainText(f"Error reading PDF file: {str(e)}\n\nTemplate: " + self.current_template_name)
            
            elif file_ext == '.json':
                # For JSON files, show formatted JSON
                try:
                    import json
                    with open(temp_file_path, 'r', encoding='utf-8') as f:
                        json_data = json.load(f)
                    formatted_json = json.dumps(json_data, indent=2)
                    # Limit to first 8000 characters
                    if len(formatted_json) > 8000:
                        formatted_json = formatted_json[:8000] + f"\n\n... ({len(formatted_json) - 8000} more characters)"
                    self.template_preview_text.setPlainText(formatted_json)
                except json.JSONDecodeError as e:
                    self.template_preview_text.setPlainText(f"Invalid JSON file: {str(e)}")
                except Exception as e:
                    self.template_preview_text.setPlainText(f"Error reading JSON file: {str(e)}")
            
            else:
                # For unknown file types, try to read as text
                try:
                    with open(temp_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read(10000)  # Read first 10000 bytes
                    if content.strip():
                        self.template_preview_text.setPlainText(f"File: {original_filename}\n\n{content}")
                    else:
                        self.template_preview_text.setPlainText(f"📄 {self.current_template_name}\n\nFile: {original_filename}\n\nPreview not available for this file type")
                except:
                    # If can't read as text, show metadata
                    file_size = temp_file_path.stat().st_size
                    file_size_kb = file_size / 1024
                    self.template_preview_text.setPlainText(f"📄 {self.current_template_name}\n\nFile: {original_filename}\nSize: {file_size_kb:.1f} KB\nType: {file_ext}\n\nPreview not available for this file type")
            
            # Clean up temp file
            if temp_file_path.exists():
                temp_file_path.unlink()
                
        except Exception as e:
            error_msg = str(e)
            if WEBENGINE_AVAILABLE and hasattr(self, 'template_preview_web'):
                # Switch to text widget (index 0)
                self.template_preview_stack.setCurrentIndex(0)
            self.template_preview_text.setPlainText(f"Error loading template preview: {error_msg}\n\nTemplate: {self.current_template_name}")
            self.log_status(f"⚠ Could not load template preview: {error_msg}")
    
    def _convert_docx_to_html_for_preview(self, docx_path: Path, file_ext: str) -> Optional[Path]:
        """Convert DOCX/DOTX to HTML for visual preview (preserves images/logos and styling)"""
        try:
            # Try using mammoth to convert DOCX to HTML (preserves images)
            try:
                import mammoth
                import zipfile
                import shutil
                import base64
                from pathlib import Path
                
                # Convert DOTX to DOCX first if needed
                preview_file_path = docx_path
                if file_ext == '.dotx':
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp_docx:
                        tmp_docx_path = Path(tmp_docx.name)
                    shutil.copy2(docx_path, tmp_docx_path)
                    # Modify content type
                    with zipfile.ZipFile(tmp_docx_path, 'r') as zin:
                        with zipfile.ZipFile(tmp_docx_path.with_suffix('.tmp.docx'), 'w', zipfile.ZIP_DEFLATED) as zout:
                            for item in zin.infolist():
                                data = zin.read(item.filename)
                                if item.filename == '[Content_Types].xml':
                                    data = data.replace(
                                        b'application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml',
                                        b'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'
                                    )
                                zout.writestr(item, data)
                    tmp_docx_path.with_suffix('.tmp.docx').replace(tmp_docx_path)
                    preview_file_path = tmp_docx_path
                
                # Convert DOCX to HTML with images embedded as base64
                def convert_image(image):
                    """Convert images to base64 for embedding in HTML"""
                    with image.open() as image_bytes:
                        image_data = image_bytes.read()
                        image_base64 = base64.b64encode(image_data).decode('utf-8')
                        return {"src": f"data:{image.content_type};base64,{image_base64}"}
                
                # Use mammoth's image converter to embed images
                with open(preview_file_path, "rb") as docx_file:
                    result = mammoth.convert_to_html(
                        docx_file,
                        convert_image=mammoth.images.img_element(convert_image)
                    )
                    html_content = result.value
                    messages = result.messages
                
                # Extract document properties for better styling
                try:
                    from docx import Document
                    doc = Document(preview_file_path)
                    # Get default font if available
                    default_font = None
                    if doc.styles and 'Normal' in doc.styles:
                        normal_style = doc.styles['Normal']
                        if normal_style.font and normal_style.font.name:
                            default_font = normal_style.font.name
                except:
                    default_font = None
                
                # Create HTML file with proper styling to match document appearance exactly
                # Use more comprehensive CSS to preserve layout
                font_family = default_font or "'Times New Roman', 'Calibri', 'Arial', serif"
                full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * {{
            box-sizing: border-box;
        }}
        body {{
            font-family: {font_family};
            font-size: 11pt;
            line-height: 1.5;
            max-width: 8.5in;
            min-width: 8.5in;
            margin: 0 auto;
            padding: 0.5in;
            background: white;
            color: #000;
        }}
        img {{
            max-width: 100%;
            height: auto;
            display: inline-block;
            vertical-align: middle;
        }}
        p {{
            margin: 6pt 0;
            text-align: left;
        }}
        p[style*="text-align:center"] {{
            text-align: center;
        }}
        p[style*="text-align:right"] {{
            text-align: right;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 10px 0;
        }}
        td, th {{
            border: 1px solid #ddd;
            padding: 8px;
            vertical-align: top;
        }}
        /* Preserve inline styles from mammoth */
        [style] {{
            /* Let inline styles take precedence */
        }}
        /* Ensure images maintain their position */
        img[style*="float:right"] {{
            float: right;
            margin-left: 10px;
        }}
        img[style*="float:left"] {{
            float: left;
            margin-right: 10px;
        }}
        /* Preserve text formatting */
        strong, b {{
            font-weight: bold;
        }}
        em, i {{
            font-style: italic;
        }}
        u {{
            text-decoration: underline;
        }}
        /* Preserve heading styles */
        h1, h2, h3, h4, h5, h6 {{
            font-weight: bold;
            margin: 12pt 0 6pt 0;
        }}
    </style>
</head>
<body>
{html_content}
</body>
</html>"""
                
                with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.html', encoding='utf-8') as tmp_html:
                    tmp_html.write(full_html)
                    html_path = Path(tmp_html.name)
                
                # Clean up converted DOCX if we created it
                if file_ext == '.dotx' and preview_file_path != docx_path and preview_file_path.exists():
                    preview_file_path.unlink()
                
                return html_path if html_path.exists() else None
            except ImportError:
                # mammoth not available
                return None
        except Exception as e:
            import logging
            logging.error(f"Error converting DOCX to HTML: {e}")
            return None
    
    def _convert_docx_to_pdf_for_preview(self, docx_path: Path, file_ext: str) -> Optional[Path]:
        """Convert DOCX/DOTX to PDF for pixel-perfect visual preview (preserves exact appearance)"""
        try:
            import zipfile
            import shutil
            import subprocess
            import os
            
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_pdf:
                pdf_path = Path(tmp_pdf.name)
            
            # Convert DOTX to DOCX first if needed
            preview_file_path = docx_path
            if file_ext == '.dotx':
                with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp_docx:
                    tmp_docx_path = Path(tmp_docx.name)
                shutil.copy2(docx_path, tmp_docx_path)
                # Modify content type
                with zipfile.ZipFile(tmp_docx_path, 'r') as zin:
                    with zipfile.ZipFile(tmp_docx_path.with_suffix('.tmp.docx'), 'w', zipfile.ZIP_DEFLATED) as zout:
                        for item in zin.infolist():
                            data = zin.read(item.filename)
                            if item.filename == '[Content_Types].xml':
                                data = data.replace(
                                    b'application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml',
                                    b'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'
                                )
                            zout.writestr(item, data)
                tmp_docx_path.with_suffix('.tmp.docx').replace(tmp_docx_path)
                preview_file_path = tmp_docx_path
            
            # Convert to PDF using LibreOffice directly via subprocess
            # This preserves exact visual appearance including logos/images
            # Find LibreOffice executable
            lo_path = None
            if os.name == 'posix':  # macOS/Linux
                # Check standard macOS location
                mac_path = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
                if os.path.exists(mac_path):
                    lo_path = mac_path
                else:
                    # Try to find in PATH
                    try:
                        result = subprocess.run(['which', 'soffice'], capture_output=True, text=True)
                        if result.returncode == 0:
                            lo_path = result.stdout.strip()
                    except:
                        pass
            else:  # Windows
                # Try common Windows locations
                win_paths = [
                    r"C:\Program Files\LibreOffice\program\soffice.exe",
                    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
                ]
                for path in win_paths:
                    if os.path.exists(path):
                        lo_path = path
                        break
            
            if not lo_path:
                raise Exception("LibreOffice not found. Please install LibreOffice.")
            
            # Convert using LibreOffice directly
            # Use --headless to run without GUI, --invisible on macOS for better hiding
            # --nologo prevents splash screen, --nodefault prevents opening default document
            # --nolockcheck prevents lock checking dialogs
            cmd = [
                lo_path,
                '--headless',
                '--invisible',  # Additional flag for macOS to prevent dock icon
                '--nologo',
                '--nodefault',
                '--nolockcheck',
                '--convert-to', 'pdf',
                '--outdir', str(pdf_path.parent),
                str(preview_file_path)
            ]
            
            # Log the conversion command for debugging
            import logging
            logging.debug(f"Running LibreOffice conversion: {' '.join(cmd)}")
            
            # On macOS, set environment variables to prevent dock icon and use headless plugin
            env = os.environ.copy()
            if os.name == 'posix':  # macOS/Linux
                env['SAL_USE_VCLPLUGIN'] = 'headless'
                # Prevent macOS from showing app in dock
                env['AQUA_NATIVE_MENUS'] = '0'
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,  # Increased timeout for large files
                env=env
            )
            
            # Log the result
            if result.returncode == 0:
                logging.debug(f"LibreOffice conversion succeeded: {result.stdout[:200]}")
            else:
                logging.warning(f"LibreOffice conversion failed (code {result.returncode}): {result.stderr[:200]}")
            
            if result.returncode != 0:
                error_msg = result.stderr or result.stdout or "Unknown error"
                raise Exception(f"LibreOffice conversion failed (code {result.returncode}): {error_msg[:200]}")
            
            # LibreOffice creates PDF with same name in output directory
            expected_pdf = pdf_path.parent / preview_file_path.with_suffix('.pdf').name
            
            # Check if PDF was created (LibreOffice uses the input filename)
            if expected_pdf.exists() and expected_pdf.stat().st_size > 0:
                # Move/rename to our desired path
                if expected_pdf != pdf_path:
                    expected_pdf.replace(pdf_path)
                # Clean up converted DOCX if we created it
                if file_ext == '.dotx' and preview_file_path != docx_path and preview_file_path.exists():
                    preview_file_path.unlink()
                return pdf_path
            else:
                # Check if PDF was created with a different name (LibreOffice sometimes modifies names)
                pdf_dir = pdf_path.parent
                pdf_files = list(pdf_dir.glob(f"{preview_file_path.stem}*.pdf"))
                if pdf_files:
                    found_pdf = pdf_files[0]
                    if found_pdf.stat().st_size > 0:
                        if found_pdf != pdf_path:
                            found_pdf.replace(pdf_path)
                        # Clean up converted DOCX if we created it
                        if file_ext == '.dotx' and preview_file_path != docx_path and preview_file_path.exists():
                            preview_file_path.unlink()
                        return pdf_path
                
                # No PDF found - raise error with details
                all_pdfs = list(pdf_dir.glob('*.pdf'))
                raise Exception(f"PDF conversion completed but file not found. Expected: {expected_pdf}, Found PDFs: {[str(p) for p in all_pdfs]}")
        except Exception as e:
            import logging
            error_msg = str(e)
            error_type = type(e).__name__
            logging.error(f"PDF conversion failed ({error_type}): {error_msg}")
            # Re-raise so caller can see the error
            raise
    
    def _show_pdf_as_text(self, pdf_path: Path):
        """Fallback: Show PDF as extracted text"""
        try:
            import PyPDF2
            with open(pdf_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                if len(pdf_reader.pages) > 0:
                    first_page = pdf_reader.pages[0]
                    content = first_page.extract_text()
                    if content.strip():
                        if len(content) > 3000:
                            content = content[:3000] + f"\n\n... ({len(content) - 3000} more characters)"
                        if len(pdf_reader.pages) > 1:
                            content += f"\n\n... ({len(pdf_reader.pages) - 1} more pages)"
                        self.template_preview_text.setPlainText(content)
                    else:
                        self.template_preview_text.setPlainText("PDF appears to be image-based or empty\n\nTemplate: " + self.current_template_name)
                else:
                    self.template_preview_text.setPlainText("PDF file is empty")
        except Exception as e:
            self.template_preview_text.setPlainText(f"Error reading PDF: {str(e)}")
    
    def _show_docx_as_text(self, docx_path: Path, file_ext: str):
        """Fallback: Show DOCX/DOTX as extracted text"""
        try:
            from docx import Document
            import zipfile
            import shutil
            
            preview_file_path = docx_path
            if file_ext == '.dotx':
                with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp_docx:
                    tmp_docx_path = Path(tmp_docx.name)
                shutil.copy2(docx_path, tmp_docx_path)
                with zipfile.ZipFile(tmp_docx_path, 'r') as zin:
                    with zipfile.ZipFile(tmp_docx_path.with_suffix('.tmp.docx'), 'w', zipfile.ZIP_DEFLATED) as zout:
                        for item in zin.infolist():
                            data = zin.read(item.filename)
                            if item.filename == '[Content_Types].xml':
                                data = data.replace(
                                    b'application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml',
                                    b'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'
                                )
                            zout.writestr(item, data)
                tmp_docx_path.with_suffix('.tmp.docx').replace(tmp_docx_path)
                preview_file_path = tmp_docx_path
            
            doc = Document(preview_file_path)
            content_parts = []
            for para in doc.paragraphs[:100]:
                if para.text.strip():
                    content_parts.append(para.text)
            
            if content_parts:
                preview_content = "\n\n".join(content_parts)
                if len(preview_content) > 15000:
                    preview_content = preview_content[:15000] + f"\n\n... ({len(preview_content) - 15000} more characters)"
                self.template_preview_text.setPlainText(preview_content)
            else:
                self.template_preview_text.setPlainText("Template file appears to be empty or contains only formatting/images")
            
            if file_ext == '.dotx' and preview_file_path != docx_path and preview_file_path.exists():
                preview_file_path.unlink()
        except Exception as e:
            self.template_preview_text.setPlainText(f"Error reading DOCX/DOTX: {str(e)}")
    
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
                    
                    # Reload templates list without updating preview (to avoid triggering LibreOffice)
                    try:
                        response = self.api_client.list_templates()
                        self.templates = response.get("templates", [])
                        # Update lock checkbox state based on updated template data
                        self.update_lock_checkbox_state()
                    except Exception as e:
                        self.log_status(f"⚠ Could not reload templates: {str(e)}")
                    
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

