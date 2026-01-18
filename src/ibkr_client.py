"""
IBKR TWS Client Module
Connects to Interactive Brokers TWS for automated trading.
Uses ib_insync library for clean API access.
"""

import threading
import logging
from typing import Optional, List, Callable, Dict, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

try:
    from ib_insync import IB, Stock, Option, MarketOrder, LimitOrder, Contract, Trade
    IB_AVAILABLE = True
except ImportError:
    IB_AVAILABLE = False
    print("Warning: ib_insync not installed. Run: pip install ib_insync")


class ConnectionStatus(Enum):
    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    ERROR = "ERROR"


@dataclass
class OrderResult:
    success: bool
    order_id: Optional[str]
    status: str
    message: str
    fill_price: Optional[float] = None
    fill_quantity: Optional[int] = None
    timestamp: Optional[datetime] = None


class IBKRClient:
    """Interactive Brokers TWS Client using ib_insync."""
    
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 7497,  # 7497 for TWS paper, 7496 for live
        client_id: int = 1,
        on_connected: Callable = None,
        on_disconnected: Callable = None,
        on_error: Callable = None,
        on_order_status: Callable = None
    ):
        self.host = host
        self.port = port
        self.client_id = client_id
        
        self.on_connected = on_connected
        self.on_disconnected = on_disconnected
        self.on_error = on_error
        self.on_order_status = on_order_status
        
        self.logger = logging.getLogger("IBKRClient")
        self.status = ConnectionStatus.DISCONNECTED
        
        self._ib: Optional[IB] = None
        self._connected = False
        self._lock = threading.Lock()
    
    @property
    def is_connected(self) -> bool:
        return self._connected and self._ib is not None and self._ib.isConnected()
    
    def connect(self) -> tuple:
        """
        Connect to TWS/IB Gateway.
        Returns (success: bool, message: str)
        """
        if not IB_AVAILABLE:
            return False, "ib_insync library not installed"
        
        try:
            self.status = ConnectionStatus.CONNECTING
            self.logger.info(f"Connecting to TWS at {self.host}:{self.port}...")
            
            self._ib = IB()
            self._ib.connect(self.host, self.port, clientId=self.client_id)
            
            # Set up event handlers
            self._ib.disconnectedEvent += self._on_disconnected
            self._ib.errorEvent += self._on_error
            
            self._connected = True
            self.status = ConnectionStatus.CONNECTED
            
            if self.on_connected:
                self.on_connected()
            
            self.logger.info("Connected to TWS successfully")
            return True, f"Connected to TWS at {self.host}:{self.port}"
            
        except Exception as e:
            self.status = ConnectionStatus.ERROR
            self.logger.error(f"Connection failed: {e}")
            return False, str(e)
    
    def disconnect(self):
        """Disconnect from TWS."""
        if self._ib:
            try:
                self._ib.disconnect()
            except:
                pass
            self._ib = None
        self._connected = False
        self.status = ConnectionStatus.DISCONNECTED
    
    def _on_disconnected(self):
        """Handle disconnection event."""
        self._connected = False
        self.status = ConnectionStatus.DISCONNECTED
        self.logger.warning("Disconnected from TWS")
        if self.on_disconnected:
            self.on_disconnected()
    
    def _on_error(self, reqId, errorCode, errorString, contract):
        """Handle error event."""
        self.logger.error(f"TWS Error {errorCode}: {errorString}")
        if self.on_error:
            self.on_error(errorCode, errorString)
    
    def get_account_summary(self) -> Dict[str, Any]:
        """Get account summary."""
        if not self.is_connected:
            return {}
        
        try:
            account_values = self._ib.accountSummary()
            summary = {}
            for av in account_values:
                summary[av.tag] = {
                    "value": av.value,
                    "currency": av.currency
                }
            return summary
        except Exception as e:
            self.logger.error(f"Failed to get account summary: {e}")
            return {}
    
    def get_positions(self) -> List[Dict]:
        """Get current positions."""
        if not self.is_connected:
            return []
        
        try:
            positions = self._ib.positions()
            return [
                {
                    "account": p.account,
                    "symbol": p.contract.symbol,
                    "secType": p.contract.secType,
                    "position": p.position,
                    "avgCost": p.avgCost
                }
                for p in positions
            ]
        except Exception as e:
            self.logger.error(f"Failed to get positions: {e}")
            return []
    
    def get_quote(self, symbol: str, sec_type: str = "STK", exchange: str = "SMART") -> Optional[float]:
        """Get current price for a symbol."""
        if not self.is_connected:
            return None
        
        try:
            if sec_type == "STK":
                contract = Stock(symbol, exchange, "USD")
            else:
                return None
            
            self._ib.qualifyContracts(contract)
            ticker = self._ib.reqMktData(contract)
            self._ib.sleep(1)  # Wait for data
            
            price = ticker.last if ticker.last > 0 else ticker.close
            self._ib.cancelMktData(contract)
            
            return price
            
        except Exception as e:
            self.logger.error(f"Failed to get quote for {symbol}: {e}")
            return None
    
    def place_market_order(
        self,
        symbol: str,
        action: str,  # "BUY" or "SELL"
        quantity: int,
        sec_type: str = "STK",
        exchange: str = "SMART"
    ) -> OrderResult:
        """Place a market order."""
        if not self.is_connected:
            return OrderResult(
                success=False,
                order_id=None,
                status="FAILED",
                message="Not connected to TWS"
            )
        
        try:
            # Create contract
            if sec_type == "STK":
                contract = Stock(symbol, exchange, "USD")
            else:
                return OrderResult(
                    success=False,
                    order_id=None,
                    status="FAILED",
                    message=f"Unsupported security type: {sec_type}"
                )
            
            # Qualify contract
            self._ib.qualifyContracts(contract)
            
            # Create market order
            order = MarketOrder(action, quantity)
            
            # Place order
            trade = self._ib.placeOrder(contract, order)
            
            # Wait for fill (with timeout)
            self._ib.sleep(2)
            
            self.logger.info(f"Order placed: {action} {quantity} {symbol}")
            
            return OrderResult(
                success=True,
                order_id=str(trade.order.orderId),
                status=trade.orderStatus.status,
                message=f"Order submitted successfully",
                fill_price=trade.orderStatus.avgFillPrice or None,
                fill_quantity=int(trade.orderStatus.filled) if trade.orderStatus.filled else None,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            self.logger.error(f"Order failed: {e}")
            return OrderResult(
                success=False,
                order_id=None,
                status="FAILED",
                message=str(e)
            )
    
    def place_option_order(
        self,
        symbol: str,
        action: str,
        quantity: int,
        expiry: str,
        strike: float,
        option_type: str,  # "C" or "P"
        exchange: str = "SMART"
    ) -> OrderResult:
        """Place an option order."""
        if not self.is_connected:
            return OrderResult(
                success=False,
                order_id=None,
                status="FAILED",
                message="Not connected to TWS"
            )
        
        try:
            # Create option contract
            contract = Option(symbol, expiry, strike, option_type, exchange)
            self._ib.qualifyContracts(contract)
            
            # Market order
            order = MarketOrder(action, quantity)
            trade = self._ib.placeOrder(contract, order)
            
            self._ib.sleep(2)
            
            return OrderResult(
                success=True,
                order_id=str(trade.order.orderId),
                status=trade.orderStatus.status,
                message="Option order submitted",
                fill_price=trade.orderStatus.avgFillPrice or None,
                fill_quantity=int(trade.orderStatus.filled) if trade.orderStatus.filled else None,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            self.logger.error(f"Option order failed: {e}")
            return OrderResult(
                success=False,
                order_id=None,
                status="FAILED",
                message=str(e)
            )
    
    def get_open_orders(self) -> List[Dict]:
        """Get all open orders."""
        if not self.is_connected:
            return []
        
        try:
            trades = self._ib.openTrades()
            return [
                {
                    "orderId": t.order.orderId,
                    "symbol": t.contract.symbol,
                    "action": t.order.action,
                    "quantity": t.order.totalQuantity,
                    "status": t.orderStatus.status,
                    "filled": t.orderStatus.filled
                }
                for t in trades
            ]
        except Exception as e:
            self.logger.error(f"Failed to get open orders: {e}")
            return []
    
    def cancel_order(self, order_id: int) -> bool:
        """Cancel an order by ID."""
        if not self.is_connected:
            return False
        
        try:
            for trade in self._ib.openTrades():
                if trade.order.orderId == order_id:
                    self._ib.cancelOrder(trade.order)
                    return True
            return False
        except Exception as e:
            self.logger.error(f"Failed to cancel order: {e}")
            return False
