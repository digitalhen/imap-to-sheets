#!/usr/bin/env python3
"""Test script to verify Google Sheets connection and writing"""

import gspread
from google.oauth2.service_account import Credentials
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive.file'
]
GOOGLE_CREDS_FILE = os.getenv('GOOGLE_CREDS_FILE', 'credentials.json')
SPREADSHEET_ID = os.getenv('SPREADSHEET_ID')

print("=" * 50)
print("Google Sheets Connection Test")
print("=" * 50)
print(f"\nCredentials file: {GOOGLE_CREDS_FILE}")
print(f"Spreadsheet ID: {SPREADSHEET_ID}")

# Connect to Google Sheets
print("\n1. Connecting to Google Sheets...")
creds = Credentials.from_service_account_file(GOOGLE_CREDS_FILE, scopes=SCOPES)
client = gspread.authorize(creds)

# Open spreadsheet
print("2. Opening spreadsheet...")
spreadsheet = client.open_by_key(SPREADSHEET_ID)
print(f"   [OK] Opened: {spreadsheet.title}")

# Get or create test worksheet
print("3. Getting worksheet...")
try:
    sheet = spreadsheet.worksheet('Test')
    print("   [OK] Found existing 'Test' worksheet")
except gspread.WorksheetNotFound:
    sheet = spreadsheet.add_worksheet(title='Test', rows=100, cols=5)
    print("   [OK] Created new 'Test' worksheet")

# Test single write
print("4. Testing single row write...")
sheet.update([[' Test', 'Value']], 'A1')
print("   [OK] Single write successful")

# Test batch write
print("5. Testing batch write (100 rows)...")
test_data = [[f'Row {i}', f'Value {i}', f'Data {i}'] for i in range(1, 101)]
sheet.append_rows(test_data, value_input_option='RAW')
print("   [OK] Batch write successful (100 rows)")

# Verify
print("6. Verifying data...")
row_count = len(sheet.get_all_values())
print(f"   [OK] Total rows in sheet: {row_count}")

print("\n" + "=" * 50)
print("[SUCCESS] All tests passed!")
print("=" * 50)
