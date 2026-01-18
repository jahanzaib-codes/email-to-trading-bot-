"""
Email-to-Raymond James Auto-Trader
Email Parser Module

Parses trade signals from emails in various formats.
"""

import re
from dataclasses import dataclass
from typing import Optional, Tuple
from enum import Enum
from datetime import datetime


class TradeAction(Enum):
    """Trade action types."""
    BUY = "BUY"
    SELL = "SELL"


class AssetType(Enum):
    """Asset types."""
    STOCK = "STOCK"
    OPTION = "OPTION"


@dataclass
class ParsedTrade:
    """Represents a parsed trade signal."""
    action: TradeAction
    asset_type: AssetType
    ticker: str
    quantity: int
    price: float
    timestamp: Optional[str] = None
    
    # Options-specific fields
    expiry_date: Optional[str] = None
    strike_price: Optional[float] = None
    option_type: Optional[str] = None  # CALL or PUT
    
    # Metadata
    profit_loss: Optional[float] = None
    raw_subject: str = ""
    raw_body: str = ""
    message_id: str = ""
    sender: str = ""
    received_at: Optional[datetime] = None

    def __str__(self) -> str:
        if self.asset_type == AssetType.OPTION:
            return f"{self.action.value} {self.quantity} {self.ticker} {self.expiry_date} {self.strike_price} {self.option_type} @ ${self.price}"
        return f"{self.action.value} {self.quantity} shares of {self.ticker} @ ${self.price}"


class EmailParser:
    """Parses email content to extract trade signals."""
    
    # Stock trading patterns
    STOCK_PATTERNS = [
        # Format 1: Simple SOLD - "SOLD IRWD 200 @ 5.64 +$185.96"
        re.compile(
            r"(SOLD|BOUGHT)\s+([A-Z]{1,5})\s+(\d+)\s+@\s+([\d.]+)",
            re.IGNORECASE
        ),
        # Format 2: First Position BOUGHT - "First Position BOUGHT 70 DRS @ 34.68 12:08:33 1.00 U2359"
        re.compile(
            r"First\s+Position\s+(BOUGHT|SOLD)\s+(\d+)\s+([A-Z]{1,5})\s+@\s+([\d.]+)\s+([\d:]+)",
            re.IGNORECASE
        ),
        # Format 3: Added to position - "added to position BOUGHT 100 PSKY @ 13.795 09:41:15 1.00 U235 Total 200 @ 13.87"
        re.compile(
            r"added\s+to\s+position\s+(BOUGHT|SOLD)\s+(\d+)\s+([A-Z]{1,5})\s+@\s+([\d.]+)\s+([\d:]+)",
            re.IGNORECASE
        ),
    ]
    
    # Options trading pattern
    # Format: "SOLD 1 SPY Jan0526 684 CALL @ 3.83 +$304.02 Profit 09:31:05 1.05 U2359"
    OPTION_PATTERN = re.compile(
        r"(SOLD|BOUGHT)\s+(\d+)\s+([A-Z]{1,5})\s+(\w+)\s+([\d.]+)\s+(CALL|PUT)\s+@\s+([\d.]+)",
        re.IGNORECASE
    )
    
    # Profit/Loss extraction pattern
    PL_PATTERN = re.compile(r"([+-])\$?([\d,]+\.?\d*)")
    
    def __init__(self, allowed_senders: list = None):
        """Initialize the parser."""
        self.allowed_senders = allowed_senders or ["DayTraderRockStar"]
    
    def parse_email(self, subject: str, body: str, sender: str = "", message_id: str = "") -> Optional[ParsedTrade]:
        """
        Parse an email to extract trade signal.
        
        Args:
            subject: Email subject line
            body: Email body content
            sender: Sender email/name
            message_id: Unique message identifier
            
        Returns:
            ParsedTrade object if successfully parsed, None otherwise
        """
        # Use body for parsing, fallback to subject
        content = body if body else subject
        
        # Validate sender
        if not self._validate_sender(sender, content):
            return None
        
        # Try to parse as option first
        option_trade = self._parse_option(content)
        if option_trade:
            option_trade.raw_subject = subject
            option_trade.raw_body = body
            option_trade.message_id = message_id
            option_trade.sender = sender
            option_trade.received_at = datetime.now()
            return option_trade
        
        # Try to parse as stock
        stock_trade = self._parse_stock(content)
        if stock_trade:
            stock_trade.raw_subject = subject
            stock_trade.raw_body = body
            stock_trade.message_id = message_id
            stock_trade.sender = sender
            stock_trade.received_at = datetime.now()
            return stock_trade
        
        return None
    
    def _validate_sender(self, sender: str, content: str) -> bool:
        """Validate if the sender is allowed."""
        # Check if sender email contains allowed sender name
        for allowed in self.allowed_senders:
            if allowed.lower() in sender.lower():
                return True
            # Also check content for sender signature
            if allowed.lower() in content.lower():
                return True
        return False
    
    def _parse_stock(self, content: str) -> Optional[ParsedTrade]:
        """Parse stock trading format."""
        for pattern in self.STOCK_PATTERNS:
            match = pattern.search(content)
            if match:
                groups = match.groups()
                
                # Different patterns have different group positions
                if "First Position" in pattern.pattern or "added to position" in pattern.pattern:
                    # Format 2 & 3: action, quantity, ticker, price, timestamp
                    action_str, quantity_str, ticker, price_str, timestamp = groups
                else:
                    # Format 1: action, ticker, quantity, price
                    action_str, ticker, quantity_str, price_str = groups
                    timestamp = None
                
                action = TradeAction.BUY if action_str.upper() == "BOUGHT" else TradeAction.SELL
                
                # Extract profit/loss if present
                profit_loss = self._extract_profit_loss(content)
                
                return ParsedTrade(
                    action=action,
                    asset_type=AssetType.STOCK,
                    ticker=ticker.upper(),
                    quantity=int(quantity_str),
                    price=float(price_str),
                    timestamp=timestamp,
                    profit_loss=profit_loss
                )
        
        return None
    
    def _parse_option(self, content: str) -> Optional[ParsedTrade]:
        """Parse options trading format."""
        match = self.OPTION_PATTERN.search(content)
        if match:
            action_str, quantity_str, ticker, expiry, strike_str, option_type = match.groups()
            
            action = TradeAction.BUY if action_str.upper() == "BOUGHT" else TradeAction.SELL
            profit_loss = self._extract_profit_loss(content)
            
            # Extract timestamp if present
            timestamp_match = re.search(r"(\d{2}:\d{2}:\d{2})", content)
            timestamp = timestamp_match.group(1) if timestamp_match else None
            
            return ParsedTrade(
                action=action,
                asset_type=AssetType.OPTION,
                ticker=ticker.upper(),
                quantity=int(quantity_str),
                price=float(re.search(r"@\s*([\d.]+)", content).group(1)),
                timestamp=timestamp,
                expiry_date=expiry,
                strike_price=float(strike_str),
                option_type=option_type.upper(),
                profit_loss=profit_loss
            )
        
        return None
    
    def _extract_profit_loss(self, content: str) -> Optional[float]:
        """Extract profit/loss value from content."""
        match = self.PL_PATTERN.search(content)
        if match:
            sign, value = match.groups()
            amount = float(value.replace(',', ''))
            return amount if sign == '+' else -amount
        return None


# Testing function
def test_parser():
    """Test the email parser with sample formats."""
    parser = EmailParser()
    
    test_cases = [
        # Stock Format 1
        {
            "subject": "SOLD IRWD 200 @ 5.64 +$185.96",
            "body": "DayTraderRockStar: SOLD IRWD 200 @ 5.64 +$185.96",
            "expected": "SELL 200 shares of IRWD @ $5.64"
        },
        # Stock Format 2
        {
            "subject": "First Position BOUGHT 70 DRS @ 34.68 12:08:33 1.00 U2359",
            "body": "DayTraderRockStar: First Position BOUGHT 70 DRS @ 34.68 12:08:33 1.00 U2359",
            "expected": "BUY 70 shares of DRS @ $34.68"
        },
        # Stock Format 3
        {
            "subject": "added to position BOUGHT 100 PSKY @ 13.795 09:41:15 1.00 U235 Total 200 @ 13.87",
            "body": "DayTraderRockStar: added to position BOUGHT 100 PSKY @ 13.795 09:41:15 1.00 U235 Total 200 @ 13.87",
            "expected": "BUY 100 shares of PSKY @ $13.795"
        },
        # Options
        {
            "subject": "SOLD 1 SPY Jan0526 684 CALL @ 3.83 +$304.02 Profit 09:31:05 1.05 U2359",
            "body": "DayTraderRockStar: SOLD 1 SPY Jan0526 684 CALL @ 3.83 +$304.02 Profit 09:31:05 1.05 U2359",
            "expected": "SELL 1 SPY Jan0526 684.0 CALL @ $3.83"
        }
    ]
    
    print("=" * 60)
    print("EMAIL PARSER TEST RESULTS")
    print("=" * 60)
    
    for i, test in enumerate(test_cases, 1):
        result = parser.parse_email(test["subject"], test["body"])
        status = "✓ PASS" if result and str(result) == test["expected"] else "✗ FAIL"
        print(f"\nTest {i}: {status}")
        print(f"  Input: {test['subject']}")
        print(f"  Expected: {test['expected']}")
        print(f"  Got: {result}")


if __name__ == "__main__":
    test_parser()
