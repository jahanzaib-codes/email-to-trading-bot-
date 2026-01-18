"""
Notification Module
Sends email and webhook notifications.
"""

import smtplib
import requests
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional


class NotificationManager:
    """Manages notifications via email and webhooks."""
    
    def __init__(self, smtp_host: str = "", smtp_port: int = 587,
                 smtp_user: str = "", smtp_pass: str = "",
                 notify_email: str = "", webhook_url: str = ""):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_pass = smtp_pass
        self.notify_email = notify_email
        self.webhook_url = webhook_url
        self.logger = logging.getLogger("Notifications")
    
    def send_email(self, subject: str, body: str) -> bool:
        """Send email notification."""
        if not all([self.smtp_host, self.smtp_user, self.notify_email]):
            return False
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = self.notify_email
            msg['Subject'] = f"[RJ Auto-Trader] {subject}"
            msg.attach(MIMEText(body, 'plain'))
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_pass)
                server.send_message(msg)
            
            return True
        except Exception as e:
            self.logger.error(f"Email failed: {e}")
            return False
    
    def send_webhook(self, message: str, level: str = "info") -> bool:
        """Send webhook notification."""
        if not self.webhook_url:
            return False
        
        try:
            payload = {"text": f"[{level.upper()}] {message}"}
            resp = requests.post(self.webhook_url, json=payload, timeout=10)
            return resp.status_code == 200
        except Exception as e:
            self.logger.error(f"Webhook failed: {e}")
            return False
    
    def notify_trade(self, trade_info: str, success: bool):
        """Notify about trade execution."""
        status = "✅ SUCCESS" if success else "❌ FAILED"
        message = f"{status}: {trade_info}"
        
        self.send_email(f"Trade {status}", message)
        self.send_webhook(message, "success" if success else "error")
    
    def notify_error(self, error: str):
        """Notify about system error."""
        self.send_email("System Error", error)
        self.send_webhook(f"🚨 ERROR: {error}", "error")
