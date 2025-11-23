#!/usr/bin/env python3
"""
IMAP Email to Google Sheets Synchronizer
Downloads emails via IMAP and maintains a Google Sheet with all email metadata and content.
Marks deleted emails instead of removing them.
"""

import imaplib
import email
from email.header import decode_header
from email.utils import parsedate_to_datetime
import gspread
from google.oauth2.service_account import Credentials
import hashlib
import json
import os
from datetime import datetime
from typing import Dict, List, Optional
import logging
import time
import re

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IMAPEmailSync:
    """Synchronizes IMAP emails to Google Sheets"""
    
    SCOPES = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive.file'
    ]
    
    # Google Sheets columns
    COLUMNS = [
        'Email ID',
        'UID',
        'Folder',
        'Message ID',
        'Date',
        'From',
        'To',
        'CC',
        'Subject',
        'Body (Text)',
        'Body (HTML)',
        'Attachments',
        'Size (bytes)',
        'Flags',
        'Status',
        'First Seen',
        'Last Seen',
        'Deleted Date'
    ]
    
    def __init__(
        self,
        imap_host: str,
        imap_user: str,
        imap_password: str,
        imap_port: int = 993,
        use_ssl: bool = True,
        folders: List[str] = None,
        google_creds_file: str = 'credentials.json',
        spreadsheet_id: str = None,
        state_file: str = 'email_sync_state.json'
    ):
        self.imap_host = imap_host
        self.imap_user = imap_user
        self.imap_password = imap_password
        self.imap_port = imap_port
        self.use_ssl = use_ssl
        self.folders = folders or ['INBOX']
        self.google_creds_file = google_creds_file
        self.spreadsheet_id = spreadsheet_id
        self.state_file = state_file
        
        self.sheet = None
        self.state = self._load_state()

        # Batch processing
        self.batch_size = 100
        self.new_emails_batch = []
        self.update_emails_batch = []
        
    def _load_state(self) -> Dict:
        """Load the state file tracking seen emails"""
        if os.path.exists(self.state_file):
            with open(self.state_file, 'r') as f:
                return json.load(f)
        return {'seen_emails': {}}
    
    def _save_state(self):
        """Save the state file"""
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)
    
    def _connect_to_google_sheets(self):
        """Initialize Google Sheets connection"""
        logger.info("Connecting to Google Sheets...")
        creds = Credentials.from_service_account_file(
            self.google_creds_file,
            scopes=self.SCOPES
        )
        client = gspread.authorize(creds)
        
        if self.spreadsheet_id:
            spreadsheet = client.open_by_key(self.spreadsheet_id)
        else:
            # Create a new spreadsheet
            spreadsheet = client.create('Email Archive')
            self.spreadsheet_id = spreadsheet.id
            logger.info(f"Created new spreadsheet: {self.spreadsheet_id}")
        
        try:
            self.sheet = spreadsheet.worksheet('Emails')
        except gspread.WorksheetNotFound:
            self.sheet = spreadsheet.add_worksheet(
                title='Emails',
                rows=1000,
                cols=len(self.COLUMNS)
            )
            # Add headers
            self.sheet.update([self.COLUMNS], 'A1')
            self.sheet.format('A1:R1', {
                'textFormat': {'bold': True},
                'backgroundColor': {'red': 0.9, 'green': 0.9, 'blue': 0.9}
            })
        
        logger.info("Google Sheets connection established")
    
    def _connect_to_imap(self) -> imaplib.IMAP4_SSL:
        """Connect to IMAP server"""
        logger.info(f"Connecting to IMAP server: {self.imap_host}:{self.imap_port}")
        
        if self.use_ssl:
            mailbox = imaplib.IMAP4_SSL(self.imap_host, self.imap_port)
        else:
            mailbox = imaplib.IMAP4(self.imap_host, self.imap_port)
        
        mailbox.login(self.imap_user, self.imap_password)
        
        logger.info("IMAP connection established")
        return mailbox
    
    def _decode_header_value(self, value: str) -> str:
        """Decode email header value"""
        if not value:
            return ''
        
        decoded_parts = []
        for part, encoding in decode_header(value):
            if isinstance(part, bytes):
                try:
                    decoded_parts.append(
                        part.decode(encoding or 'utf-8', errors='replace')
                    )
                except:
                    decoded_parts.append(part.decode('utf-8', errors='replace'))
            else:
                decoded_parts.append(str(part))
        
        return ' '.join(decoded_parts)
    
    def _extract_body(self, msg: email.message.Message) -> tuple:
        """Extract text and HTML body from email"""
        text_body = ''
        html_body = ''
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get('Content-Disposition', ''))
                
                if 'attachment' not in content_disposition:
                    if content_type == 'text/plain':
                        try:
                            text_body = part.get_payload(decode=True).decode(
                                part.get_content_charset() or 'utf-8',
                                errors='replace'
                            )
                        except:
                            pass
                    elif content_type == 'text/html':
                        try:
                            html_body = part.get_payload(decode=True).decode(
                                part.get_content_charset() or 'utf-8',
                                errors='replace'
                            )
                        except:
                            pass
        else:
            content_type = msg.get_content_type()
            try:
                payload = msg.get_payload(decode=True).decode(
                    msg.get_content_charset() or 'utf-8',
                    errors='replace'
                )
                if content_type == 'text/plain':
                    text_body = payload
                elif content_type == 'text/html':
                    html_body = payload
            except:
                pass
        
        return text_body, html_body
    
    def _get_attachments(self, msg: email.message.Message) -> str:
        """Get list of attachment filenames"""
        attachments = []
        
        if msg.is_multipart():
            for part in msg.walk():
                content_disposition = str(part.get('Content-Disposition', ''))
                if 'attachment' in content_disposition:
                    filename = part.get_filename()
                    if filename:
                        attachments.append(self._decode_header_value(filename))
        
        return ', '.join(attachments) if attachments else ''
    
    def _generate_email_id(self, msg: email.message.Message, uid: str, folder: str) -> str:
        """Generate a unique ID for the email"""
        # Use Message-ID if available, otherwise hash the content
        message_id = msg.get('Message-ID', '')
        if message_id:
            return hashlib.sha256(message_id.encode()).hexdigest()[:16]
        
        # Fallback: hash key components including folder and UID
        content = f"{folder}{uid}{msg.get('Date', '')}{msg.get('From', '')}{msg.get('Subject', '')}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def _parse_email(self, raw_email: bytes, uid: str, folder: str, flags: str) -> Dict:
        """Parse email and extract metadata"""
        msg = email.message_from_bytes(raw_email)
        
        # Extract headers
        email_id = self._generate_email_id(msg, uid, folder)
        message_id = msg.get('Message-ID', '')
        
        date_str = msg.get('Date', '')
        try:
            date_obj = parsedate_to_datetime(date_str)
            date_formatted = date_obj.isoformat()
        except:
            date_formatted = date_str
        
        from_addr = self._decode_header_value(msg.get('From', ''))
        to_addr = self._decode_header_value(msg.get('To', ''))
        cc_addr = self._decode_header_value(msg.get('CC', ''))
        subject = self._decode_header_value(msg.get('Subject', ''))
        
        # Extract body
        text_body, html_body = self._extract_body(msg)
        
        # Get attachments
        attachments = self._get_attachments(msg)
        
        # Email size
        size = len(raw_email)
        
        # Determine status based on flags
        status = 'Deleted' if '\\Deleted' in flags else 'Active'
        
        now = datetime.now().isoformat()
        
        return {
            'email_id': email_id,
            'uid': uid,
            'folder': folder,
            'message_id': message_id,
            'date': date_formatted,
            'from': from_addr,
            'to': to_addr,
            'cc': cc_addr,
            'subject': subject,
            'text_body': text_body[:50000],  # Limit body size for sheets
            'html_body': html_body[:50000],
            'attachments': attachments,
            'size': size,
            'flags': flags,
            'status': status,
            'first_seen': now,
            'last_seen': now,
            'deleted_date': now if status == 'Deleted' else ''
        }
    
    def _get_existing_emails(self) -> Dict[str, int]:
        """Get mapping of email IDs to row numbers from sheet"""
        all_values = self.sheet.get_all_values()
        email_map = {}
        
        for idx, row in enumerate(all_values[1:], start=2):  # Skip header
            if row and len(row) > 0:
                email_id = row[0]
                if email_id:
                    email_map[email_id] = idx
        
        return email_map
    
    def _flush_batches(self):
        """Flush accumulated batches to spreadsheet"""
        # Flush new emails
        if self.new_emails_batch:
            logger.info(f"Writing batch of {len(self.new_emails_batch)} new emails to sheet...")
            self.sheet.append_rows(self.new_emails_batch, value_input_option='RAW')
            logger.info(f"Batch written successfully")
            self.new_emails_batch = []

        # Flush updates
        if self.update_emails_batch:
            logger.info(f"Updating batch of {len(self.update_emails_batch)} emails in sheet...")
            for row_num, row_data in self.update_emails_batch:
                self.sheet.update([row_data], f'A{row_num}:R{row_num}', value_input_option='RAW')
            logger.info(f"Batch updated successfully")
            self.update_emails_batch = []

    def _update_or_insert_email(self, email_data: Dict, existing_map: Dict[str, int]):
        """Update existing email or insert new one (batched)"""
        email_id = email_data['email_id']

        row_data = [
            email_data['email_id'],
            email_data['uid'],
            email_data['folder'],
            email_data['message_id'],
            email_data['date'],
            email_data['from'],
            email_data['to'],
            email_data['cc'],
            email_data['subject'],
            email_data['text_body'],
            email_data['html_body'],
            email_data['attachments'],
            str(email_data['size']),
            email_data['flags'],
            email_data['status'],
            email_data['first_seen'],
            email_data['last_seen'],
            email_data['deleted_date']
        ]

        if email_id in existing_map:
            # Update existing row (preserve first_seen, update last_seen and status)
            row_num = existing_map[email_id]
            existing_row = self.sheet.row_values(row_num)

            # Preserve first_seen date
            if len(existing_row) > 15 and existing_row[15]:
                row_data[15] = existing_row[15]

            # Add to update batch
            self.update_emails_batch.append((row_num, row_data))
        else:
            # Add to new emails batch
            self.new_emails_batch.append(row_data)

        # Flush if batch is full
        if len(self.new_emails_batch) >= self.batch_size or len(self.update_emails_batch) >= self.batch_size:
            self._flush_batches()
    
    def _mark_deleted_emails(self, current_email_ids: set, existing_map: Dict[str, int]):
        """Mark emails that no longer exist on server as deleted"""
        now = datetime.now().isoformat()
        
        for email_id, row_num in existing_map.items():
            if email_id not in current_email_ids:
                existing_row = self.sheet.row_values(row_num)
                
                # Only mark as deleted if not already marked
                if len(existing_row) > 14 and existing_row[14] != 'Deleted':
                    self.sheet.update([['Deleted']], f'O{row_num}')  # Status
                    self.sheet.update([[now]], f'R{row_num}')  # Deleted date
                    logger.info(f"Marked as deleted: {existing_row[8][:50] if len(existing_row) > 8 else 'Unknown'}")
    
    def _process_email_batch(self, mailbox: imaplib.IMAP4_SSL, email_ids: List[bytes], folder: str, existing_map: Dict[str, int], current_email_ids: set):
        """Process a batch of emails - fetch, parse, and write to sheet"""
        for email_id in email_ids:
            try:
                # Fetch email data and flags
                status, msg_data = mailbox.fetch(email_id, '(RFC822 FLAGS UID)')
                if status != 'OK':
                    continue

                # Parse the response
                raw_email = None
                flags = ''
                uid = email_id.decode()

                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        raw_email = response_part[1]
                    elif isinstance(response_part, bytes):
                        # Extract flags from response
                        flag_match = re.search(rb'FLAGS \(([^)]*)\)', response_part)
                        if flag_match:
                            flags = flag_match.group(1).decode()
                        # Extract UID
                        uid_match = re.search(rb'UID (\d+)', response_part)
                        if uid_match:
                            uid = uid_match.group(1).decode()

                if raw_email:
                    email_data = self._parse_email(raw_email, uid, folder, flags)

                    # Skip if already synced and unchanged
                    if email_data['email_id'] in self.state['seen_emails']:
                        current_email_ids.add(email_data['email_id'])
                        continue

                    current_email_ids.add(email_data['email_id'])

                    # Update or insert
                    self._update_or_insert_email(email_data, existing_map)

                    # Update state
                    self.state['seen_emails'][email_data['email_id']] = {
                        'subject': email_data['subject'],
                        'folder': email_data['folder'],
                        'last_seen': email_data['last_seen']
                    }

            except Exception as e:
                logger.error(f"Error processing email {email_id} from {folder}: {e}")
                continue
    
    def sync(self):
        """Main synchronization method"""
        try:
            # Connect to Google Sheets
            self._connect_to_google_sheets()
            
            # Connect to IMAP server
            mailbox = self._connect_to_imap()
            
            # Get existing emails from sheet
            existing_map = self._get_existing_emails()
            logger.info(f"Found {len(existing_map)} emails in sheet")
            
            # Track current email IDs
            current_email_ids = set()
            
            # Process each folder
            for folder in self.folders:
                logger.info(f"Processing folder: {folder}")

                # Select the folder
                try:
                    status, count = mailbox.select(f'"{folder}"', readonly=True)
                    if status != 'OK':
                        logger.warning(f"Could not select folder: {folder}")
                        continue
                except Exception as e:
                    logger.error(f"Error selecting folder {folder}: {e}")
                    continue

                # Search for all emails
                status, messages = mailbox.search(None, 'ALL')
                if status != 'OK':
                    logger.warning(f"Could not search folder: {folder}")
                    continue

                email_ids = messages[0].split()
                total = len(email_ids)
                logger.info(f"Found {total} emails in folder: {folder}")

                # Process emails in batches
                fetch_batch_size = 100
                for i in range(0, len(email_ids), fetch_batch_size):
                    batch = email_ids[i:i + fetch_batch_size]
                    batch_num = i // fetch_batch_size + 1
                    total_batches = (len(email_ids) + fetch_batch_size - 1) // fetch_batch_size

                    logger.info(f"Processing batch {batch_num}/{total_batches} ({len(batch)} emails) in {folder}")

                    # Process this batch
                    self._process_email_batch(mailbox, batch, folder, existing_map, current_email_ids)

                    # Flush to spreadsheet after each batch
                    self._flush_batches()

                    # Save state after each batch
                    self._save_state()

            # Final flush
            self._flush_batches()

            # Mark deleted emails (emails that existed before but not now)
            self._mark_deleted_emails(current_email_ids, existing_map)
            
            # Close connection
            mailbox.logout()
            
            # Save state
            self._save_state()
            
            logger.info("Synchronization completed successfully")
            logger.info(f"Spreadsheet ID: {self.spreadsheet_id}")
            logger.info(f"Total emails processed: {len(current_email_ids)}")
            
        except Exception as e:
            logger.error(f"Synchronization failed: {e}")
            raise


def main():
    """Main entry point"""
    # Configuration - use environment variables for security
    config = {
        'imap_host': os.getenv('IMAP_HOST', 'imap.gmail.com'),
        'imap_user': os.getenv('IMAP_USER'),
        'imap_password': os.getenv('IMAP_PASSWORD'),
        'imap_port': int(os.getenv('IMAP_PORT', '993')),
        'folders': os.getenv('IMAP_FOLDERS', 'INBOX').split(','),
        'google_creds_file': os.getenv('GOOGLE_CREDS_FILE', 'credentials.json'),
        'spreadsheet_id': os.getenv('SPREADSHEET_ID'),  # Optional, will create if not provided
    }
    
    # Validate required config
    if not config['imap_user'] or not config['imap_password']:
        logger.error("IMAP_USER and IMAP_PASSWORD environment variables must be set")
        return
    
    # Create syncer and run
    syncer = IMAPEmailSync(**config)
    syncer.sync()


if __name__ == '__main__':
    main()
