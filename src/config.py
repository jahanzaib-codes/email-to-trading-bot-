"""
Email-to-Raymond James Auto-Trader
Configuration Module

Handles all application configuration loading and validation.
"""

import os
from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path


@dataclass
class EmailConfig:
    """Email server configuration."""
    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    username: str = ""
    password: str = ""
    check_interval: int = 5  # seconds
    allowed_senders: List[str] = field(default_factory=lambda: ["DayTraderRockStar"])


@dataclass
class RaymondJamesConfig:
    """Raymond James API configuration."""
    api_base_url: str = "https://api.raymondjames.com"
    username: str = ""
    password: str = ""
    account_id: str = ""


@dataclass
class SMSConfig:
    """SMS/OTP configuration."""
    provider: str = "twilio"
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""


@dataclass
class RiskConfig:
    """Risk management configuration."""
    kill_switch_enabled: bool = False
    max_shares_per_trade: int = 1000
    max_notional_value: float = 50000.0
    slippage_guard_enabled: bool = True
    slippage_tolerance_percent: float = 2.0


@dataclass
class TradingHoursConfig:
    """Trading hours configuration."""
    start_time: str = "09:30"
    end_time: str = "16:00"
    trading_days: List[str] = field(default_factory=lambda: ["MON", "TUE", "WED", "THU", "FRI"])


@dataclass
class NotificationConfig:
    """Notification configuration."""
    notify_email: str = ""
    webhook_url: str = ""


@dataclass
class LoggingConfig:
    """Logging configuration."""
    log_level: str = "INFO"
    log_rotation_size: str = "10MB"
    log_retention_days: int = 30


@dataclass
class AppConfig:
    """Main application configuration."""
    email: EmailConfig = field(default_factory=EmailConfig)
    raymond_james: RaymondJamesConfig = field(default_factory=RaymondJamesConfig)
    sms: SMSConfig = field(default_factory=SMSConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    trading_hours: TradingHoursConfig = field(default_factory=TradingHoursConfig)
    notifications: NotificationConfig = field(default_factory=NotificationConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Load configuration from environment variables."""
        return cls(
            email=EmailConfig(
                imap_host=os.getenv("EMAIL_IMAP_HOST", "imap.gmail.com"),
                imap_port=int(os.getenv("EMAIL_IMAP_PORT", "993")),
                username=os.getenv("EMAIL_USERNAME", ""),
                password=os.getenv("EMAIL_PASSWORD", ""),
                check_interval=int(os.getenv("EMAIL_CHECK_INTERVAL", "5")),
                allowed_senders=os.getenv("ALLOWED_SENDERS", "DayTraderRockStar").split(",")
            ),
            raymond_james=RaymondJamesConfig(
                api_base_url=os.getenv("RJ_API_BASE_URL", "https://api.raymondjames.com"),
                username=os.getenv("RJ_USERNAME", ""),
                password=os.getenv("RJ_PASSWORD", ""),
                account_id=os.getenv("RJ_ACCOUNT_ID", "")
            ),
            sms=SMSConfig(
                provider=os.getenv("SMS_PROVIDER", "twilio"),
                twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
                twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", ""),
                twilio_phone_number=os.getenv("TWILIO_PHONE_NUMBER", "")
            ),
            risk=RiskConfig(
                kill_switch_enabled=os.getenv("KILL_SWITCH_ENABLED", "false").lower() == "true",
                max_shares_per_trade=int(os.getenv("MAX_SHARES_PER_TRADE", "1000")),
                max_notional_value=float(os.getenv("MAX_NOTIONAL_VALUE", "50000")),
                slippage_guard_enabled=os.getenv("SLIPPAGE_GUARD_ENABLED", "true").lower() == "true",
                slippage_tolerance_percent=float(os.getenv("SLIPPAGE_TOLERANCE_PERCENT", "2.0"))
            ),
            trading_hours=TradingHoursConfig(
                start_time=os.getenv("TRADING_START_TIME", "09:30"),
                end_time=os.getenv("TRADING_END_TIME", "16:00"),
                trading_days=os.getenv("TRADING_DAYS", "MON,TUE,WED,THU,FRI").split(",")
            ),
            notifications=NotificationConfig(
                notify_email=os.getenv("NOTIFY_EMAIL", ""),
                webhook_url=os.getenv("WEBHOOK_URL", "")
            ),
            logging=LoggingConfig(
                log_level=os.getenv("LOG_LEVEL", "INFO"),
                log_rotation_size=os.getenv("LOG_ROTATION_SIZE", "10MB"),
                log_retention_days=int(os.getenv("LOG_RETENTION_DAYS", "30"))
            )
        )

    def validate(self) -> List[str]:
        """Validate configuration and return list of errors."""
        errors = []
        
        if not self.email.username:
            errors.append("Email username is required")
        if not self.email.password:
            errors.append("Email password is required")
        if not self.raymond_james.username:
            errors.append("Raymond James username is required")
        if not self.raymond_james.password:
            errors.append("Raymond James password is required")
        if not self.raymond_james.account_id:
            errors.append("Raymond James account ID is required")
            
        return errors

    def save_to_env(self, filepath: str = ".env"):
        """Save configuration to .env file."""
        lines = [
            "# ===== EMAIL CONFIGURATION =====",
            f"EMAIL_IMAP_HOST={self.email.imap_host}",
            f"EMAIL_IMAP_PORT={self.email.imap_port}",
            f"EMAIL_USERNAME={self.email.username}",
            f"EMAIL_PASSWORD={self.email.password}",
            f"EMAIL_CHECK_INTERVAL={self.email.check_interval}",
            f"ALLOWED_SENDERS={','.join(self.email.allowed_senders)}",
            "",
            "# ===== RAYMOND JAMES API =====",
            f"RJ_API_BASE_URL={self.raymond_james.api_base_url}",
            f"RJ_USERNAME={self.raymond_james.username}",
            f"RJ_PASSWORD={self.raymond_james.password}",
            f"RJ_ACCOUNT_ID={self.raymond_james.account_id}",
            "",
            "# ===== SMS OTP CONFIGURATION =====",
            f"SMS_PROVIDER={self.sms.provider}",
            f"TWILIO_ACCOUNT_SID={self.sms.twilio_account_sid}",
            f"TWILIO_AUTH_TOKEN={self.sms.twilio_auth_token}",
            f"TWILIO_PHONE_NUMBER={self.sms.twilio_phone_number}",
            "",
            "# ===== RISK CONTROLS =====",
            f"KILL_SWITCH_ENABLED={str(self.risk.kill_switch_enabled).lower()}",
            f"MAX_SHARES_PER_TRADE={self.risk.max_shares_per_trade}",
            f"MAX_NOTIONAL_VALUE={self.risk.max_notional_value}",
            f"SLIPPAGE_GUARD_ENABLED={str(self.risk.slippage_guard_enabled).lower()}",
            f"SLIPPAGE_TOLERANCE_PERCENT={self.risk.slippage_tolerance_percent}",
            "",
            "# ===== TRADING HOURS (EST) =====",
            f"TRADING_START_TIME={self.trading_hours.start_time}",
            f"TRADING_END_TIME={self.trading_hours.end_time}",
            f"TRADING_DAYS={','.join(self.trading_hours.trading_days)}",
            "",
            "# ===== NOTIFICATIONS =====",
            f"NOTIFY_EMAIL={self.notifications.notify_email}",
            f"WEBHOOK_URL={self.notifications.webhook_url}",
            "",
            "# ===== LOGGING =====",
            f"LOG_LEVEL={self.logging.log_level}",
            f"LOG_ROTATION_SIZE={self.logging.log_rotation_size}",
            f"LOG_RETENTION_DAYS={self.logging.log_retention_days}",
        ]
        
        with open(filepath, 'w') as f:
            f.write('\n'.join(lines))
