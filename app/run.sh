#!/bin/bash
# Launcher script for Resume Formatter Desktop App
# This ensures the virtual environment is activated

cd "$(dirname "$0")"
source venv/bin/activate
python3 main.py

