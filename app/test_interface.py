#!/usr/bin/env python3
"""Simple test script to verify the interface components without GUI"""

import sys
from pathlib import Path

# Test imports
print("Testing imports...")
try:
    from api_client import APIClient
    print("✓ api_client imports OK")
except Exception as e:
    print(f"✗ api_client import failed: {e}")
    sys.exit(1)

try:
    # Try importing PyQt6 (might not be installed)
    from PyQt6.QtWidgets import QApplication
    print("✓ PyQt6 available")
    PYQT_AVAILABLE = True
except ImportError:
    print("⚠ PyQt6 not installed (required for GUI)")
    PYQT_AVAILABLE = False

# Test API client
print("\nTesting API client...")
try:
    client = APIClient()
    print(f"✓ API client created, base URL: {client.base_url}")
    
    # Test health check
    print("\nTesting API connection...")
    is_healthy = client.health_check()
    if is_healthy:
        print("✓ API is available and responding")
    else:
        print("⚠ API is not responding (make sure backend is running)")
except Exception as e:
    print(f"✗ API client test failed: {e}")

# Test GUI imports (if PyQt available)
if PYQT_AVAILABLE:
    print("\nTesting GUI components...")
    try:
        from app import ResumeFormatterApp
        print("✓ ResumeFormatterApp class imports OK")
        
        # Create a minimal app instance (without showing window)
        app = QApplication(sys.argv)
        window = ResumeFormatterApp()
        print("✓ ResumeFormatterApp instance created successfully")
        print("✓ All GUI components initialized")
    except Exception as e:
        print(f"✗ GUI test failed: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "="*50)
print("Interface test complete!")
if not PYQT_AVAILABLE:
    print("\nTo run the GUI, install dependencies:")
    print("  pip install -r requirements.txt")
else:
    print("\nTo run the application:")
    print("  python main.py")

