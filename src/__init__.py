"""
Email-to-Raymond James Auto-Trader
Source Package
"""

from .config import AppConfig
from .email_parser import EmailParser, ParsedTrade, TradeAction, AssetType
from .email_monitor import EmailMonitor
from .risk_engine import RiskEngine
from .order_executor import OrderExecutor, RaymondJamesClient
from .sms_otp_handler import SMSOTPHandler, ManualOTPHandler
from .database import TradeDatabase
from .notifications import NotificationManager

__all__ = [
    'AppConfig',
    'EmailParser', 'ParsedTrade', 'TradeAction', 'AssetType',
    'EmailMonitor',
    'RiskEngine',
    'OrderExecutor', 'RaymondJamesClient',
    'SMSOTPHandler', 'ManualOTPHandler',
    'TradeDatabase',
    'NotificationManager'
]
