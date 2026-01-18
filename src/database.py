"""
Trade Database Module
SQLite database for trade history and logging.
"""

import sqlite3
from datetime import datetime
from typing import List, Optional
from dataclasses import asdict
import json
import logging


class TradeDatabase:
    """SQLite database for trade storage."""
    
    def __init__(self, db_path: str = "data/trades.db"):
        self.db_path = db_path
        self.logger = logging.getLogger("TradeDB")
        self._init_db()
    
    def _init_db(self):
        """Initialize database tables."""
        import os
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id TEXT UNIQUE,
            action TEXT,
            asset_type TEXT,
            ticker TEXT,
            quantity INTEGER,
            price REAL,
            timestamp TEXT,
            expiry_date TEXT,
            strike_price REAL,
            option_type TEXT,
            order_id TEXT,
            order_status TEXT,
            fill_price REAL,
            fill_quantity INTEGER,
            created_at TEXT,
            raw_subject TEXT,
            raw_body TEXT
        )''')
        
        conn.commit()
        conn.close()
    
    def save_trade(self, trade_data: dict) -> int:
        """Save a trade record."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''INSERT OR REPLACE INTO trades 
            (message_id, action, asset_type, ticker, quantity, price, timestamp,
             expiry_date, strike_price, option_type, order_id, order_status,
             fill_price, fill_quantity, created_at, raw_subject, raw_body)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (trade_data.get('message_id'), trade_data.get('action'),
             trade_data.get('asset_type'), trade_data.get('ticker'),
             trade_data.get('quantity'), trade_data.get('price'),
             trade_data.get('timestamp'), trade_data.get('expiry_date'),
             trade_data.get('strike_price'), trade_data.get('option_type'),
             trade_data.get('order_id'), trade_data.get('order_status'),
             trade_data.get('fill_price'), trade_data.get('fill_quantity'),
             datetime.now().isoformat(), trade_data.get('raw_subject'),
             trade_data.get('raw_body')))
        
        trade_id = c.lastrowid
        conn.commit()
        conn.close()
        return trade_id
    
    def get_trades(self, limit: int = 50) -> List[dict]:
        """Get recent trades."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        c.execute('SELECT * FROM trades ORDER BY created_at DESC LIMIT ?', (limit,))
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return rows
    
    def get_trade_by_id(self, trade_id: int) -> Optional[dict]:
        """Get a trade by ID."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        c.execute('SELECT * FROM trades WHERE id = ?', (trade_id,))
        row = c.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_stats(self) -> dict:
        """Get trade statistics."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('SELECT COUNT(*) FROM trades')
        total = c.fetchone()[0]
        
        c.execute("SELECT COUNT(*) FROM trades WHERE action='BUY'")
        buys = c.fetchone()[0]
        
        c.execute("SELECT COUNT(*) FROM trades WHERE action='SELL'")
        sells = c.fetchone()[0]
        
        conn.close()
        return {"total": total, "buys": buys, "sells": sells}
