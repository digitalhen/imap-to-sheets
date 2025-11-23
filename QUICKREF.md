# Quick Reference Guide

## Installation

```bash
./setup.sh
```

## Configuration

Edit `.env`:
```bash
IMAP_HOST=imap.gmail.com
IMAP_USER=your-email@gmail.com
IMAP_PASSWORD=your-app-password
IMAP_FOLDERS=INBOX,Sent
SPREADSHEET_ID=
```

Place `credentials.json` in the same directory.

## Running

### Manual Run
```bash
./run_sync.sh
```

Or:
```bash
python imap_email_sync.py
```

### Cron Jobs

**Hourly:**
```bash
0 * * * * cd /path/to/project && ./run_sync.sh >> /var/log/email_sync.log 2>&1
```

**Daily at 2 AM:**
```bash
0 2 * * * cd /path/to/project && ./run_sync.sh >> /var/log/email_sync.log 2>&1
```

**Every 15 minutes:**
```bash
*/15 * * * * cd /path/to/project && ./run_sync.sh >> /var/log/email_sync.log 2>&1
```

## Gmail Setup

### Enable IMAP
1. Gmail Settings → Forwarding and POP/IMAP
2. Enable IMAP
3. Save changes

### App Password
1. Google Account → Security
2. Turn on 2-Step Verification
3. App Passwords → Select "Mail"
4. Generate password
5. Use this in `.env` as `IMAP_PASSWORD`

## Common IMAP Folders

### Gmail
- `INBOX`
- `[Gmail]/Sent Mail`
- `[Gmail]/All Mail`
- `[Gmail]/Drafts`
- `[Gmail]/Trash`
- `[Gmail]/Spam`

### Outlook/Office 365
- `INBOX`
- `Sent Items`
- `Drafts`
- `Deleted Items`

### Yahoo
- `Inbox`
- `Sent`
- `Draft`
- `Trash`

## Troubleshooting

### Check logs
```bash
tail -f /var/log/email_sync.log
```

### Test IMAP connection
```python
import imaplib
mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login('user@gmail.com', 'password')
print(mail.list())
mail.logout()
```

### List available folders
```python
import imaplib
mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login('user@gmail.com', 'password')
status, folders = mail.list()
for folder in folders:
    print(folder.decode())
mail.logout()
```

### Reset state (re-sync all emails)
```bash
rm email_sync_state.json
```

## Google Sheets Columns

1. Email ID - Unique identifier
2. UID - IMAP UID
3. Folder - Email folder
4. Message ID - Email message ID
5. Date - Send date
6. From - Sender
7. To - Recipients
8. CC - CC recipients
9. Subject - Email subject
10. Body (Text) - Plain text
11. Body (HTML) - HTML content
12. Attachments - File names
13. Size (bytes) - Email size
14. Flags - IMAP flags
15. Status - Active/Deleted
16. First Seen - First sync time
17. Last Seen - Last sync time
18. Deleted Date - When marked deleted

## API Quotas

**Google Sheets API (Free)**
- 300 requests per minute per project
- 100 requests per 100 seconds per user

**Rate Limiting**
- Script includes 0.5s delay between emails
- ~2 emails per second
- ~7,200 emails per hour

## File Descriptions

- `imap_email_sync.py` - Main sync script
- `requirements.txt` - Python dependencies
- `credentials.json` - Google service account key
- `.env` - Configuration (not in repo)
- `email_sync_state.json` - Sync state tracking
- `setup.sh` - Setup helper script
- `run_sync.sh` - Execution wrapper
- `README.md` - Full documentation
- `QUICKREF.md` - This file
