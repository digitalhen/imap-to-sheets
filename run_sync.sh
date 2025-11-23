#!/bin/bash

# IMAP Email Sync Runner Script
# This script ensures the virtual environment is activated and runs the sync

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Run the sync
echo "Starting IMAP email sync at $(date)"
python imap_email_sync.py

# Check exit status
if [ $? -eq 0 ]; then
    echo "Sync completed successfully at $(date)"
else
    echo "Sync failed at $(date)" >&2
    exit 1
fi
