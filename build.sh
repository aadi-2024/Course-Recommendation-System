#!/usr/bin/env bash
# Exit on error
set -o errexit

echo "Installing Python dependencies..."
pip install -r backend/requirements.txt

echo "Initializing SQLite database with personas..."
python backend/database.py

echo "Build complete."
