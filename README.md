# IMAP Email to Google Sheets Synchronizer

Automatically sync your IMAP emails to Google Sheets with full metadata tracking. Deleted emails are marked but never removed from the spreadsheet.

## Features

- ✅ Downloads all emails from IMAP server
- ✅ Extracts complete metadata (from, to, subject, date, etc.)
- ✅ Captures both text and HTML email bodies
- ✅ Lists attachments
- ✅ Tracks email flags and status
- ✅ Supports multiple folders
- ✅ Marks deleted emails instead of removing them
- ✅ Maintains historical records (first seen, last seen)
- ✅ Cron-compatible for scheduled syncing
- ✅ State tracking to avoid duplicates

## Prerequisites

1. Python 3.7 or higher
2. Google Cloud Project with Sheets API enabled
3. IMAP-enabled email account

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Google Sheets API

#### Option A: Service Account (Recommended for automation)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Sheets API:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Google Sheets API"
   - Click "Enable"
4. Create a Service Account:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "Service Account"
   - Fill in the details and click "Create"
   - Skip granting additional permissions
   - Click "Done"
5. Create a JSON key:
   - Click on the created service account
   - Go to "Keys" tab
   - Click "Add Key" > "Create new key"
   - Select "JSON" and click "Create"
   - Save the downloaded file as `credentials.json` in the project directory
6. Share your Google Sheet with the service account email (found in the JSON file)

#### Option B: OAuth (For personal use)

Follow [gspread OAuth documentation](https://docs.gspread.org/en/latest/oauth2.html)

### 3. Configure IMAP Email Account

#### Gmail

1. Enable IMAP in Gmail settings:
   - Settings > Forwarding and POP/IMAP > Enable IMAP
2. Generate App Password:
   - Go to Google Account > Security
   - Enable 2-Step Verification
   - Go to App Passwords
   - Generate password for "Mail"
   - Use this password in your configuration

#### Other Providers

- **Outlook/Office365**: `imap.outlook.com`, port 993
- **Yahoo**: `imap.mail.yahoo.com`, port 993
- **iCloud**: `imap.mail.me.com`, port 993

### 4. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```bash
# IMAP Configuration
IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USER=your-email@gmail.com
IMAP_PASSWORD=your-app-password

# Folders to sync (comma-separated)
IMAP_FOLDERS=INBOX,Sent,[Gmail]/All Mail

# Google Sheets
GOOGLE_CREDS_FILE=credentials.json
SPREADSHEET_ID=  # Leave empty to create new sheet
```

### 5. Load Environment Variables

```bash
# Linux/Mac
export $(cat .env | xargs)

# Or use python-dotenv
pip install python-dotenv
```

If using python-dotenv, add this to the top of `imap_email_sync.py`:

```python
from dotenv import load_dotenv
load_dotenv()
```

## Usage

### Basic Usage

```bash
python imap_email_sync.py
```

### First Run

On first run, the script will:
1. Create a new Google Sheet (if SPREADSHEET_ID not provided)
2. Download all emails from specified folders
3. Create a state file (`email_sync_state.json`) to track synced emails
4. Output the Spreadsheet ID for future use

### Subsequent Runs

The script will:
1. Update existing emails if they've changed
2. Add new emails
3. Mark deleted emails (never removes them from sheet)
4. Update last seen timestamps

### Cron Setup

To run automatically every hour:

```bash
crontab -e
```

Add this line:

```bash
0 * * * * cd /path/to/project && /usr/bin/python3 imap_email_sync.py >> /var/log/email_sync.log 2>&1
```

For daily sync at 2 AM:

```bash
0 2 * * * cd /path/to/project && /usr/bin/python3 imap_email_sync.py >> /var/log/email_sync.log 2>&1
```

## Google Sheets Structure

The spreadsheet contains the following columns:

| Column | Description |
|--------|-------------|
| Email ID | Unique hash identifier |
| UID | IMAP UID |
| Folder | IMAP folder name |
| Message ID | Email Message-ID header |
| Date | Email sent date |
| From | Sender email address |
| To | Recipient email addresses |
| CC | CC email addresses |
| Subject | Email subject |
| Body (Text) | Plain text body (max 50,000 chars) |
| Body (HTML) | HTML body (max 50,000 chars) |
| Attachments | Comma-separated attachment filenames |
| Size (bytes) | Email size in bytes |
| Flags | IMAP flags (\\Seen, \\Deleted, etc.) |
| Status | Active or Deleted |
| First Seen | Timestamp when first synced |
| Last Seen | Timestamp of last sync |
| Deleted Date | When email was marked deleted |

## Advanced Configuration

### Sync Multiple Folders

```bash
IMAP_FOLDERS=INBOX,Sent,Drafts,[Gmail]/All Mail
```

### Use Existing Spreadsheet

1. Create or find your Google Sheet
2. Get the spreadsheet ID from the URL:
   ```
   https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit
   ```
3. Set it in `.env`:
   ```bash
   SPREADSHEET_ID=your-spreadsheet-id-here
   ```

### Custom State File Location

Modify in the script:

```python
syncer = IMAPEmailSync(
    ...
    state_file='/path/to/custom/state.json'
)
```

## Troubleshooting

### Authentication Errors

- **Gmail**: Make sure you're using an App Password, not your regular password
- **2FA**: Enable 2-factor authentication and generate app-specific password
- **"Less secure apps"**: Google has deprecated this; use App Passwords instead

### Google Sheets API Quota

- Free tier: 100 requests per 100 seconds per user
- The script includes rate limiting (0.5s delay between emails)
- For large mailboxes, consider batching updates

### Large Mailboxes

For mailboxes with thousands of emails:
1. Start with INBOX only
2. Gradually add more folders
3. Consider running during off-hours
4. Monitor the state file size

### IMAP Folder Names

Gmail uses special folder names:
- `[Gmail]/All Mail`
- `[Gmail]/Sent Mail`
- `[Gmail]/Trash`
- `[Gmail]/Spam`

List available folders:

```python
import imaplib
mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login('user@gmail.com', 'password')
print(mail.list())
```

## File Structure

```
.
├── imap_email_sync.py       # Main script
├── requirements.txt          # Python dependencies
├── credentials.json          # Google service account key (gitignored)
├── .env                      # Environment variables (gitignored)
├── .env.example             # Environment template
├── email_sync_state.json    # Sync state (gitignored)
└── README.md                # This file
```

## Security Notes

⚠️ **Never commit sensitive files:**
- `credentials.json`
- `.env`
- `email_sync_state.json`

Add to `.gitignore`:

```
credentials.json
.env
email_sync_state.json
*.log
```

## Performance Tips

1. **Batch Processing**: Process emails in batches to reduce API calls
2. **Selective Folders**: Only sync necessary folders
3. **Body Truncation**: Email bodies are limited to 50,000 characters
4. **State Tracking**: The state file prevents re-processing emails

## Limitations

- Email bodies truncated to 50,000 characters (Google Sheets cell limit)
- Attachments listed by filename only (not downloaded)
- Rate limited to avoid API quotas
- IMAP must be enabled on email account

## License

MIT License - Feel free to modify and use as needed.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review IMAP folder names for your provider
3. Verify Google Sheets API permissions
4. Check logs for detailed error messages
