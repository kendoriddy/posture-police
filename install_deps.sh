#!/bin/bash
# Quick install script for Posture Police dependencies

echo "Installing Posture Police dependencies..."
echo ""

# Install all dependencies from requirements.txt
pip3 install -r requirements.txt

echo ""
echo "Installation complete!"
echo "Run the app with: python3 posture_police.py"

