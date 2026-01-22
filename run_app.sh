#!/bin/bash
# Launcher script for Resume Formatter Desktop App
# Run this from the project root directory

cd "$(dirname "$0")/app"
source venv/bin/activate
python3 main.py
