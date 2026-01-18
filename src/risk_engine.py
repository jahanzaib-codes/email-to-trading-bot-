"""
Email-to-Raymond James Auto-Trader
Risk Engine Module

Implements all risk controls and safety checks.
"""

import hashlib
from datetime import datetime, timedelta
from typing import Optional, List, Tuple
from dataclasses import dataclass
import logging
import pytz

from .email_parser import ParsedTrade, TradeAction


@dataclass
class RiskCheckResult:
    """Result of a risk check."""
    passed: bool
    message: str
    check_name: str


class RiskEngine:
    """Implements risk controls and safety checks."""
    
    def __init__(
        self,
        kill_switch_enabled: bool = False,
        max_shares_per_trade: int = 1000,
        max_notional_value: float = 50000.0,
        slippage_guard_enabled: bool = True,
        slippage_tolerance_percent: float = 2.0,
        trading_start_time: str = "09:30",
        trading_end_time: str = "16:00",
        trading_days: List[str] = None,
        duplicate_window_seconds: int = 60
    ):
        """Initialize the risk engine."""
        self.kill_switch_enabled = kill_switch_enabled
        self.max_shares_per_trade = max_shares_per_trade
        self.max_notional_value = max_notional_value
        self.slippage_guard_enabled = slippage_guard_enabled
        self.slippage_tolerance_percent = slippage_tolerance_percent
        self.trading_start_time = trading_start_time
        self.trading_end_time = trading_end_time
        self.trading_days = trading_days or ["MON", "TUE", "WED", "THU", "FRI"]
        self.duplicate_window_seconds = duplicate_window_seconds
        
        self.logger = logging.getLogger("RiskEngine")
        
        # Duplicate tracking
        self._processed_trades: dict = {}  # hash -> timestamp
        self._message_ids: set = set()
        
        # EST timezone for trading hours
        self.est_tz = pytz.timezone("US/Eastern")
    
    def enable_kill_switch(self):
        """Enable the kill switch - stop all trading."""
        self.kill_switch_enabled = True
        self.logger.warning("KILL SWITCH ENABLED - All trading halted!")
        
    def disable_kill_switch(self):
        """Disable the kill switch - resume trading."""
        self.kill_switch_enabled = False
        self.logger.info("Kill switch disabled - Trading resumed")
    
    def check_trade(self, trade: ParsedTrade, current_price: Optional[float] = None) -> Tuple[bool, List[RiskCheckResult]]:
        """
        Run all risk checks on a trade.
        
        Args:
            trade: The parsed trade to check
            current_price: Current market price for slippage check
            
        Returns:
            Tuple of (all_passed: bool, results: list of RiskCheckResult)
        """
        results = []
        
        # 1. Kill Switch Check
        result = self._check_kill_switch()
        results.append(result)
        if not result.passed:
            return False, results
        
        # 2. Duplicate Check
        result = self._check_duplicate(trade)
        results.append(result)
        if not result.passed:
            return False, results
        
        # 3. Trading Hours Check
        result = self._check_trading_hours()
        results.append(result)
        if not result.passed:
            return False, results
        
        # 4. Position Size Check
        result = self._check_position_size(trade)
        results.append(result)
        if not result.passed:
            return False, results
        
        # 5. Notional Value Check
        result = self._check_notional_value(trade)
        results.append(result)
        if not result.passed:
            return False, results
        
        # 6. Slippage Check (if enabled and price provided)
        if self.slippage_guard_enabled and current_price is not None:
            result = self._check_slippage(trade, current_price)
            results.append(result)
            if not result.passed:
                return False, results
        
        return True, results
    
    def _check_kill_switch(self) -> RiskCheckResult:
        """Check if kill switch is enabled."""
        if self.kill_switch_enabled:
            return RiskCheckResult(
                passed=False,
                message="Kill switch is ENABLED - Trading halted",
                check_name="Kill Switch"
            )
        return RiskCheckResult(
            passed=True,
            message="Kill switch is disabled",
            check_name="Kill Switch"
        )
    
    def _check_duplicate(self, trade: ParsedTrade) -> RiskCheckResult:
        """Check for duplicate trades."""
        now = datetime.now()
        
        # Check message ID
        if trade.message_id and trade.message_id in self._message_ids:
            return RiskCheckResult(
                passed=False,
                message=f"Duplicate message ID: {trade.message_id[:20]}...",
                check_name="Duplicate Check"
            )
        
        # Create content hash
        trade_hash = self._create_trade_hash(trade)
        
        if trade_hash in self._processed_trades:
            last_time = self._processed_trades[trade_hash]
            if (now - last_time).total_seconds() < self.duplicate_window_seconds:
                return RiskCheckResult(
                    passed=False,
                    message=f"Duplicate trade detected within {self.duplicate_window_seconds}s window",
                    check_name="Duplicate Check"
                )
        
        # Record this trade
        if trade.message_id:
            self._message_ids.add(trade.message_id)
        self._processed_trades[trade_hash] = now
        
        # Clean old entries
        self._cleanup_old_entries()
        
        return RiskCheckResult(
            passed=True,
            message="No duplicate detected",
            check_name="Duplicate Check"
        )
    
    def _check_trading_hours(self) -> RiskCheckResult:
        """Check if current time is within trading hours."""
        now = datetime.now(self.est_tz)
        
        # Check day
        day_abbrev = now.strftime("%a").upper()[:3]
        if day_abbrev not in self.trading_days:
            return RiskCheckResult(
                passed=False,
                message=f"Today ({day_abbrev}) is not a trading day",
                check_name="Trading Hours"
            )
        
        # Check time
        start_parts = self.trading_start_time.split(":")
        end_parts = self.trading_end_time.split(":")
        
        start_time = now.replace(
            hour=int(start_parts[0]),
            minute=int(start_parts[1]),
            second=0,
            microsecond=0
        )
        end_time = now.replace(
            hour=int(end_parts[0]),
            minute=int(end_parts[1]),
            second=0,
            microsecond=0
        )
        
        if not (start_time <= now <= end_time):
            return RiskCheckResult(
                passed=False,
                message=f"Outside trading hours ({self.trading_start_time} - {self.trading_end_time} EST)",
                check_name="Trading Hours"
            )
        
        return RiskCheckResult(
            passed=True,
            message=f"Within trading hours ({now.strftime('%H:%M')} EST)",
            check_name="Trading Hours"
        )
    
    def _check_position_size(self, trade: ParsedTrade) -> RiskCheckResult:
        """Check if trade size is within limits."""
        if trade.quantity > self.max_shares_per_trade:
            return RiskCheckResult(
                passed=False,
                message=f"Quantity {trade.quantity} exceeds max {self.max_shares_per_trade}",
                check_name="Position Size"
            )
        
        return RiskCheckResult(
            passed=True,
            message=f"Quantity {trade.quantity} within limit of {self.max_shares_per_trade}",
            check_name="Position Size"
        )
    
    def _check_notional_value(self, trade: ParsedTrade) -> RiskCheckResult:
        """Check if notional value is within limits."""
        notional = trade.quantity * trade.price
        
        if notional > self.max_notional_value:
            return RiskCheckResult(
                passed=False,
                message=f"Notional ${notional:,.2f} exceeds max ${self.max_notional_value:,.2f}",
                check_name="Notional Value"
            )
        
        return RiskCheckResult(
            passed=True,
            message=f"Notional ${notional:,.2f} within limit of ${self.max_notional_value:,.2f}",
            check_name="Notional Value"
        )
    
    def _check_slippage(self, trade: ParsedTrade, current_price: float) -> RiskCheckResult:
        """Check if slippage is within tolerance."""
        email_price = trade.price
        diff_percent = abs(current_price - email_price) / email_price * 100
        
        if diff_percent > self.slippage_tolerance_percent:
            return RiskCheckResult(
                passed=False,
                message=f"Slippage {diff_percent:.2f}% exceeds {self.slippage_tolerance_percent}% tolerance (Email: ${email_price}, Current: ${current_price})",
                check_name="Slippage Guard"
            )
        
        return RiskCheckResult(
            passed=True,
            message=f"Slippage {diff_percent:.2f}% within {self.slippage_tolerance_percent}% tolerance",
            check_name="Slippage Guard"
        )
    
    def _create_trade_hash(self, trade: ParsedTrade) -> str:
        """Create a hash for trade content."""
        content = f"{trade.action.value}:{trade.ticker}:{trade.quantity}:{trade.price}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _cleanup_old_entries(self):
        """Remove old entries from tracking dictionaries."""
        cutoff = datetime.now() - timedelta(seconds=self.duplicate_window_seconds * 10)
        
        old_hashes = [
            h for h, t in self._processed_trades.items()
            if t < cutoff
        ]
        
        for h in old_hashes:
            del self._processed_trades[h]
    
    def get_status(self) -> dict:
        """Get current risk engine status."""
        now = datetime.now(self.est_tz)
        
        return {
            "kill_switch_enabled": self.kill_switch_enabled,
            "trading_hours_active": self._check_trading_hours().passed,
            "current_time_est": now.strftime("%H:%M:%S"),
            "trading_hours": f"{self.trading_start_time} - {self.trading_end_time}",
            "max_shares_per_trade": self.max_shares_per_trade,
            "max_notional_value": self.max_notional_value,
            "slippage_guard_enabled": self.slippage_guard_enabled,
            "slippage_tolerance": f"{self.slippage_tolerance_percent}%",
            "processed_trades_count": len(self._processed_trades)
        }
