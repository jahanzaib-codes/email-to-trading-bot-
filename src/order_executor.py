"""
Email-to-Raymond James Auto-Trader
Order Executor Module

Handles order execution via Raymond James API.
"""

import time
import logging
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import requests
import json

from .email_parser import ParsedTrade, TradeAction, AssetType


class OrderStatus(Enum):
    """Order status types."""
    PENDING = "PENDING"
    SUBMITTED = "SUBMITTED"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"


@dataclass
class OrderResult:
    """Result of order execution."""
    success: bool
    order_id: Optional[str]
    status: OrderStatus
    message: str
    fill_price: Optional[float] = None
    fill_quantity: Optional[int] = None
    timestamp: Optional[datetime] = None
    raw_response: Optional[dict] = None


class RaymondJamesClient:
    """Client for Raymond James API."""
    
    def __init__(
        self,
        api_base_url: str,
        username: str,
        password: str,
        account_id: str,
        sms_otp_callback=None
    ):
        """
        Initialize the Raymond James client.
        
        Args:
            api_base_url: Base URL for RJ API
            username: RJ username
            password: RJ password
            account_id: Trading account ID
            sms_otp_callback: Callback function to retrieve OTP
        """
        self.api_base_url = api_base_url.rstrip('/')
        self.username = username
        self.password = password
        self.account_id = account_id
        self.sms_otp_callback = sms_otp_callback
        
        self.logger = logging.getLogger("RJClient")
        
        self._session = requests.Session()
        self._access_token: Optional[str] = None
        self._token_expiry: Optional[datetime] = None
        self._authenticated = False
    
    def authenticate(self) -> Tuple[bool, str]:
        """
        Authenticate with Raymond James.
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Step 1: Initial login request
            self.logger.info("Starting authentication...")
            
            login_response = self._session.post(
                f"{self.api_base_url}/auth/login",
                json={
                    "username": self.username,
                    "password": self.password
                },
                timeout=30
            )
            
            if login_response.status_code == 401:
                return False, "Invalid credentials"
            
            if login_response.status_code != 200:
                return False, f"Login failed: {login_response.status_code}"
            
            login_data = login_response.json()
            
            # Step 2: Check if OTP is required
            if login_data.get("requires_otp", False):
                self.logger.info("OTP required, waiting for SMS...")
                
                if not self.sms_otp_callback:
                    return False, "OTP required but no OTP callback configured"
                
                # Wait for OTP (callback should retrieve from SMS provider)
                otp = self.sms_otp_callback()
                
                if not otp:
                    return False, "Failed to retrieve OTP"
                
                # Submit OTP
                otp_response = self._session.post(
                    f"{self.api_base_url}/auth/verify-otp",
                    json={
                        "session_token": login_data.get("session_token"),
                        "otp": otp
                    },
                    timeout=30
                )
                
                if otp_response.status_code != 200:
                    return False, "OTP verification failed"
                
                auth_data = otp_response.json()
            else:
                auth_data = login_data
            
            # Store access token
            self._access_token = auth_data.get("access_token")
            self._token_expiry = datetime.now()  # Would parse from response
            self._authenticated = True
            
            self.logger.info("Authentication successful")
            return True, "Authentication successful"
            
        except requests.exceptions.Timeout:
            return False, "Authentication timeout"
        except requests.exceptions.RequestException as e:
            return False, f"Network error: {str(e)}"
        except Exception as e:
            self.logger.error(f"Authentication error: {e}")
            return False, f"Authentication error: {str(e)}"
    
    def is_authenticated(self) -> bool:
        """Check if currently authenticated."""
        return self._authenticated and self._access_token is not None
    
    def place_order(self, trade: ParsedTrade) -> OrderResult:
        """
        Place a market order.
        
        Args:
            trade: The parsed trade to execute
            
        Returns:
            OrderResult with execution details
        """
        if not self.is_authenticated():
            return OrderResult(
                success=False,
                order_id=None,
                status=OrderStatus.FAILED,
                message="Not authenticated"
            )
        
        try:
            # Build order payload
            order_payload = self._build_order_payload(trade)
            
            self.logger.info(f"Placing order: {trade}")
            
            # Submit order
            response = self._session.post(
                f"{self.api_base_url}/accounts/{self.account_id}/orders",
                json=order_payload,
                headers={"Authorization": f"Bearer {self._access_token}"},
                timeout=30
            )
            
            if response.status_code == 201:
                order_data = response.json()
                
                return OrderResult(
                    success=True,
                    order_id=order_data.get("order_id"),
                    status=OrderStatus.SUBMITTED,
                    message="Order submitted successfully",
                    timestamp=datetime.now(),
                    raw_response=order_data
                )
            
            elif response.status_code == 400:
                return OrderResult(
                    success=False,
                    order_id=None,
                    status=OrderStatus.REJECTED,
                    message=f"Order rejected: {response.json().get('error', 'Unknown error')}"
                )
            
            else:
                return OrderResult(
                    success=False,
                    order_id=None,
                    status=OrderStatus.FAILED,
                    message=f"Order failed: HTTP {response.status_code}"
                )
                
        except requests.exceptions.Timeout:
            return OrderResult(
                success=False,
                order_id=None,
                status=OrderStatus.FAILED,
                message="Order submission timeout"
            )
        except Exception as e:
            self.logger.error(f"Order execution error: {e}")
            return OrderResult(
                success=False,
                order_id=None,
                status=OrderStatus.FAILED,
                message=f"Order error: {str(e)}"
            )
    
    def _build_order_payload(self, trade: ParsedTrade) -> dict:
        """Build order payload for API submission."""
        if trade.asset_type == AssetType.OPTION:
            return {
                "account_id": self.account_id,
                "order_type": "MARKET",
                "action": trade.action.value,
                "asset_type": "OPTION",
                "symbol": trade.ticker,
                "quantity": trade.quantity,
                "option_details": {
                    "expiry": trade.expiry_date,
                    "strike": trade.strike_price,
                    "type": trade.option_type
                },
                "time_in_force": "DAY"
            }
        else:
            return {
                "account_id": self.account_id,
                "order_type": "MARKET",
                "action": trade.action.value,
                "asset_type": "STOCK",
                "symbol": trade.ticker,
                "quantity": trade.quantity,
                "time_in_force": "DAY"
            }
    
    def get_order_status(self, order_id: str) -> Optional[dict]:
        """Get status of an order."""
        if not self.is_authenticated():
            return None
        
        try:
            response = self._session.get(
                f"{self.api_base_url}/accounts/{self.account_id}/orders/{order_id}",
                headers={"Authorization": f"Bearer {self._access_token}"},
                timeout=15
            )
            
            if response.status_code == 200:
                return response.json()
            
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to get order status: {e}")
            return None
    
    def get_quote(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol."""
        if not self.is_authenticated():
            return None
        
        try:
            response = self._session.get(
                f"{self.api_base_url}/quotes/{symbol}",
                headers={"Authorization": f"Bearer {self._access_token}"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("last_price") or data.get("bid")
            
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to get quote: {e}")
            return None
    
    def logout(self):
        """Logout and invalidate session."""
        try:
            if self._access_token:
                self._session.post(
                    f"{self.api_base_url}/auth/logout",
                    headers={"Authorization": f"Bearer {self._access_token}"},
                    timeout=10
                )
        except:
            pass
        finally:
            self._access_token = None
            self._authenticated = False
            self._session.close()


class OrderExecutor:
    """Manages order execution workflow."""
    
    def __init__(self, rj_client: RaymondJamesClient):
        """Initialize the order executor."""
        self.rj_client = rj_client
        self.logger = logging.getLogger("OrderExecutor")
        
    def execute_trade(self, trade: ParsedTrade) -> OrderResult:
        """
        Execute a trade.
        
        Args:
            trade: The parsed trade to execute
            
        Returns:
            OrderResult with execution details
        """
        self.logger.info(f"Executing trade: {trade}")
        
        # Ensure authenticated
        if not self.rj_client.is_authenticated():
            success, message = self.rj_client.authenticate()
            if not success:
                return OrderResult(
                    success=False,
                    order_id=None,
                    status=OrderStatus.FAILED,
                    message=f"Authentication failed: {message}"
                )
        
        # Place the order
        result = self.rj_client.place_order(trade)
        
        # Log result
        if result.success:
            self.logger.info(f"Order placed successfully: {result.order_id}")
        else:
            self.logger.error(f"Order failed: {result.message}")
        
        return result
