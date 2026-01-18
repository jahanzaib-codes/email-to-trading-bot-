"""
SMS OTP Handler Module
Handles automated retrieval of SMS OTP codes.
"""

import time
import logging
import re
from typing import Optional, Callable
from datetime import datetime, timedelta


class SMSOTPHandler:
    """Handles automated SMS OTP retrieval."""
    
    def __init__(self, provider: str = "twilio", account_sid: str = "", 
                 auth_token: str = "", phone_number: str = "",
                 otp_timeout_seconds: int = 120, poll_interval_seconds: int = 2):
        self.provider = provider
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.phone_number = phone_number
        self.otp_timeout_seconds = otp_timeout_seconds
        self.poll_interval_seconds = poll_interval_seconds
        self.logger = logging.getLogger("SMSOTPHandler")
        self._client = None
        
        if provider == "twilio" and account_sid and auth_token:
            try:
                from twilio.rest import Client as TwilioClient
                self._client = TwilioClient(account_sid, auth_token)
            except Exception as e:
                self.logger.error(f"Failed to initialize Twilio: {e}")
    
    def wait_for_otp(self, start_time: Optional[datetime] = None) -> Optional[str]:
        if not self._client:
            return None
        start_time = start_time or datetime.now()
        deadline = datetime.now() + timedelta(seconds=self.otp_timeout_seconds)
        
        while datetime.now() < deadline:
            try:
                messages = self._client.messages.list(to=self.phone_number, date_sent_after=start_time)
                for msg in messages:
                    otp = self._extract_otp(msg.body)
                    if otp:
                        return otp
            except Exception as e:
                self.logger.error(f"Error: {e}")
            time.sleep(self.poll_interval_seconds)
        return None
    
    def _extract_otp(self, body: str) -> Optional[str]:
        patterns = [r"code\s*:?\s*(\d{4,8})", r"OTP\s*:?\s*(\d{4,8})", r"(\d{6})"]
        for p in patterns:
            m = re.search(p, body, re.I)
            if m:
                return m.group(1)
        return None
    
    def test_connection(self) -> tuple:
        if not self._client:
            return False, "SMS client not initialized"
        try:
            self._client.api.accounts(self.account_sid).fetch()
            return True, "Connected to Twilio"
        except Exception as e:
            return False, str(e)


class ManualOTPHandler:
    """Fallback handler for manual OTP entry."""
    def __init__(self, otp_callback: Callable[[], Optional[str]] = None):
        self.otp_callback = otp_callback
    
    def wait_for_otp(self, start_time=None) -> Optional[str]:
        return self.otp_callback() if self.otp_callback else None
