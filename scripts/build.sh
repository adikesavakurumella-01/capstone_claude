#!/usr/bin/env bash
# Build script for the L&H Pipeline project — EPMCDMETST-81134

set -e

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Running tests with coverage..."
python -m pytest stories/ --cov=src --cov-report=term-missing

echo "Running YAML validation..."
python validate_yaml.py

echo "Build complete."
