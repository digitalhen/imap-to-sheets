#!/bin/bash

# IMAP Email Sync Setup Script
# This script helps you set up the email sync tool

echo "=========================================="
echo "IMAP Email to Google Sheets Sync - Setup"
echo "=========================================="
echo ""

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.7 or higher."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "✅ Found Python $PYTHON_VERSION"
echo ""

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "✅ Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo ""
echo "📦 Installing dependencies..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt
echo "✅ Dependencies installed"

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo ""
    echo "📝 Creating .env configuration file..."
    cp .env.example .env
    echo "✅ .env file created"
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env file with your credentials:"
    echo "   - IMAP_USER: Your email address"
    echo "   - IMAP_PASSWORD: Your app password"
    echo "   - IMAP_HOST: Your IMAP server (default: imap.gmail.com)"
    echo "   - IMAP_FOLDERS: Folders to sync (default: INBOX)"
else
    echo ""
    echo "✅ .env file already exists"
fi

# Check for credentials.json
echo ""
if [ ! -f "credentials.json" ]; then
    echo "⚠️  credentials.json not found"
    echo ""
    echo "You need to set up Google Sheets API:"
    echo "1. Go to https://console.cloud.google.com/"
    echo "2. Create a project and enable Google Sheets API"
    echo "3. Create a Service Account"
    echo "4. Download the JSON key and save it as 'credentials.json'"
    echo ""
    echo "See README.md for detailed instructions."
else
    echo "✅ credentials.json found"
fi

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Edit .env with your email credentials"
echo "2. Ensure credentials.json is in place"
echo "3. Run: ./run_sync.sh"
echo ""
echo "For cron setup, see README.md"
echo ""
