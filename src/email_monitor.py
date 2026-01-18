"""
Email-to-Raymond James Auto-Trader
Email Monitor Module

Monitors email inbox for new trade signals in near real-time.
"""

import imaplib
import email
from email.header import decode_header
import time
import threading
from typing import Callable, Optional, List
from datetime import datetime
import logging

from .email_parser import EmailParser, ParsedTrade


class EmailMonitor:
    """Monitors email inbox for new trade signals."""
    
    def __init__(
        self,
        imap_host: str,
        imap_port: int,
        username: str,
        password: str,
        check_interval: int = 5,
        allowed_senders: List[str] = None,
        on_trade_signal: Callable[[ParsedTrade], None] = None,
        on_error: Callable[[Exception], None] = None,
        on_status_change: Callable[[str], None] = None
    ):
        """
        Initialize the email monitor.
        
        Args:
            imap_host: IMAP server hostname
            imap_port: IMAP server port
            username: Email username
            password: Email password (app password for Gmail)
            check_interval: Seconds between inbox checks
            allowed_senders: List of allowed sender names/emails
            on_trade_signal: Callback when trade signal is detected
            on_error: Callback when error occurs
            on_status_change: Callback for status updates
        """
        self.imap_host = imap_host
        self.imap_port = imap_port
        self.username = username
        self.password = password
        self.check_interval = check_interval
        
        self.on_trade_signal = on_trade_signal
        self.on_error = on_error
        self.on_status_change = on_status_change
        
        self.parser = EmailParser(allowed_senders or ["DayTraderRockStar"])
        self.logger = logging.getLogger("EmailMonitor")
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._mail: Optional[imaplib.IMAP4_SSL] = None
        self._processed_ids: set = set()
        
    def start(self):
        """Start monitoring the inbox."""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        self._update_status("Monitoring started")
        
    def stop(self):
        """Stop monitoring the inbox."""
        self._running = False
        if self._mail:
            try:
                self._mail.logout()
            except:
                pass
            self._mail = None
        self._update_status("Monitoring stopped")
        
    def is_running(self) -> bool:
        """Check if monitoring is active."""
        return self._running
    
    def _update_status(self, status: str):
        """Update status via callback."""
        self.logger.info(status)
        if self.on_status_change:
            self.on_status_change(status)
    
    def _connect(self) -> bool:
        """Connect to IMAP server."""
        try:
            self._mail = imaplib.IMAP4_SSL(self.imap_host, self.imap_port)
            self._mail.login(self.username, self.password)
            self._mail.select("INBOX")
            self._update_status("Connected to email server")
            return True
        except Exception as e:
            self.logger.error(f"Connection failed: {e}")
            if self.on_error:
                self.on_error(e)
            return False
    
    def _monitor_loop(self):
        """Main monitoring loop."""
        while self._running:
            try:
                if not self._mail:
                    if not self._connect():
                        time.sleep(30)  # Wait before retry
                        continue
                
                self._check_inbox()
                
            except imaplib.IMAP4.abort:
                self._mail = None
                self._update_status("Connection lost, reconnecting...")
                
            except Exception as e:
                self.logger.error(f"Monitor error: {e}")
                if self.on_error:
                    self.on_error(e)
                    
            time.sleep(self.check_interval)
    
    def _check_inbox(self):
        """Check inbox for new messages."""
        try:
            # Search for unread messages
            self._mail.select("INBOX")
            status, messages = self._mail.search(None, "UNSEEN")
            
            if status != "OK":
                return
            
            message_ids = messages[0].split()
            
            for msg_id in message_ids:
                if msg_id in self._processed_ids:
                    continue
                    
                self._process_message(msg_id)
                self._processed_ids.add(msg_id)
                
        except Exception as e:
            self.logger.error(f"Inbox check failed: {e}")
            raise
    
    def _process_message(self, msg_id: bytes):
        """Process a single email message."""
        try:
            status, msg_data = self._mail.fetch(msg_id, "(RFC822)")
            
            if status != "OK":
                return
            
            msg = email.message_from_bytes(msg_data[0][1])
            
            # Extract headers
            subject = self._decode_header(msg.get("Subject", ""))
            sender = self._decode_header(msg.get("From", ""))
            message_id = msg.get("Message-ID", str(msg_id))
            
            # Extract body
            body = self._get_body(msg)
            
            self._update_status(f"Processing: {subject[:50]}...")
            
            # Parse the trade signal
            trade = self.parser.parse_email(subject, body, sender, message_id)
            
            if trade:
                self._update_status(f"Trade signal detected: {trade}")
                if self.on_trade_signal:
                    self.on_trade_signal(trade)
            else:
                self._update_status(f"No trade signal in: {subject[:30]}...")
                
        except Exception as e:
            self.logger.error(f"Message processing failed: {e}")
            if self.on_error:
                self.on_error(e)
    
    def _decode_header(self, header: str) -> str:
        """Decode email header."""
        if not header:
            return ""
        
        decoded_parts = decode_header(header)
        result = []
        
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                try:
                    result.append(part.decode(encoding or "utf-8"))
                except:
                    result.append(part.decode("utf-8", errors="ignore"))
            else:
                result.append(part)
                
        return " ".join(result)
    
    def _get_body(self, msg) -> str:
        """Extract email body."""
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    try:
                        return part.get_payload(decode=True).decode()
                    except:
                        pass
        else:
            try:
                return msg.get_payload(decode=True).decode()
            except:
                pass
        return ""
    
    def test_connection(self) -> tuple:
        """
        Test email connection.
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            mail = imaplib.IMAP4_SSL(self.imap_host, self.imap_port)
            mail.login(self.username, self.password)
            mail.select("INBOX")
            
            # Get inbox count
            status, messages = mail.search(None, "ALL")
            count = len(messages[0].split()) if status == "OK" else 0
            
            mail.logout()
            return True, f"Connected successfully! Inbox contains {count} messages."
            
        except Exception as e:
            return False, f"Connection failed: {str(e)}"
