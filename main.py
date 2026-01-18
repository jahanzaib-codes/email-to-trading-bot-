"""
Email-to-IBKR Auto-Trader
Modern GUI Application with IBKR TWS Integration
Fully Resizable with Tabbed Settings
"""

import customtkinter as ctk
from PIL import Image, ImageDraw
import threading
import logging
import os
import json
from datetime import datetime
from typing import Optional, Dict, Any
import sys

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Create directories first
os.makedirs('logs', exist_ok=True)
os.makedirs('data', exist_ok=True)
os.makedirs('config', exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("AutoTrader")

# Theme settings
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Color Palette
COLORS = {
    "bg_dark": "#0f0f1a",
    "bg_card": "#1a1a2e",
    "bg_card_hover": "#252542",
    "accent_green": "#00d26a",
    "accent_red": "#ff4757",
    "accent_blue": "#3b82f6",
    "accent_purple": "#8b5cf6",
    "accent_orange": "#f59e0b",
    "text_primary": "#ffffff",
    "text_secondary": "#94a3b8",
    "border": "#2d2d44"
}


class GlowingButton(ctk.CTkButton):
    """Button with hover glow effect."""
    
    def __init__(self, master, glow_color=None, **kwargs):
        self.glow_color = glow_color or COLORS["accent_blue"]
        super().__init__(master, **kwargs)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
    
    def _on_enter(self, e):
        self.configure(border_width=2, border_color=self.glow_color)
    
    def _on_leave(self, e):
        self.configure(border_width=0)


class AnimatedStatusDot(ctk.CTkFrame):
    """Animated status indicator."""
    
    def __init__(self, master, label: str = "", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.canvas = ctk.CTkCanvas(self, width=16, height=16, 
                                     bg=COLORS["bg_card"], highlightthickness=0)
        self.canvas.pack(side="left", padx=(0, 8))
        
        self.dot = self.canvas.create_oval(3, 3, 13, 13, fill="gray", outline="")
        self.pulse_ring = self.canvas.create_oval(0, 0, 16, 16, outline="", width=2)
        
        self.label = ctk.CTkLabel(self, text=label, font=ctk.CTkFont(size=13))
        self.label.pack(side="left")
        
        self._active = False
        self._pulse_alpha = 0
    
    def set_active(self, active: bool, text: str = None):
        self._active = active
        color = COLORS["accent_green"] if active else COLORS["accent_red"]
        self.canvas.itemconfig(self.dot, fill=color)
        if text:
            self.label.configure(text=text)
        
        if active:
            self._start_pulse(color)
    
    def _start_pulse(self, color):
        self.canvas.itemconfig(self.pulse_ring, outline=color)


class ModernCard(ctk.CTkFrame):
    """Modern glassmorphism-style card."""
    
    def __init__(self, master, title: str = "", icon: str = "", **kwargs):
        super().__init__(
            master, 
            corner_radius=16,
            fg_color=COLORS["bg_card"],
            border_width=1,
            border_color=COLORS["border"],
            **kwargs
        )
        
        if title:
            header = ctk.CTkFrame(self, fg_color="transparent")
            header.pack(fill="x", padx=16, pady=(16, 8))
            
            if icon:
                ctk.CTkLabel(header, text=icon, font=ctk.CTkFont(size=18)).pack(side="left", padx=(0, 8))
            
            ctk.CTkLabel(
                header, 
                text=title, 
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color=COLORS["text_primary"]
            ).pack(side="left")


class StatCard(ctk.CTkFrame):
    """Statistics card with icon and value."""
    
    def __init__(self, master, title: str, value: str, icon: str, color: str, **kwargs):
        super().__init__(
            master,
            corner_radius=12,
            fg_color=COLORS["bg_card"],
            **kwargs
        )
        
        # Icon container
        icon_frame = ctk.CTkFrame(self, width=45, height=45, corner_radius=10, fg_color=color)
        icon_frame.pack(side="left", padx=12, pady=12)
        icon_frame.pack_propagate(False)
        ctk.CTkLabel(icon_frame, text=icon, font=ctk.CTkFont(size=20)).place(relx=0.5, rely=0.5, anchor="center")
        
        # Text container
        text_frame = ctk.CTkFrame(self, fg_color="transparent")
        text_frame.pack(side="left", fill="both", expand=True, pady=12, padx=(0, 12))
        
        self.value_label = ctk.CTkLabel(
            text_frame, 
            text=value, 
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        self.value_label.pack(anchor="w")
        
        ctk.CTkLabel(
            text_frame, 
            text=title, 
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
    
    def update_value(self, value: str):
        self.value_label.configure(text=value)


class TradeListItem(ctk.CTkFrame):
    """Individual trade item in the list."""
    
    def __init__(self, master, trade: dict, **kwargs):
        super().__init__(
            master, 
            corner_radius=10, 
            fg_color=COLORS["bg_card_hover"],
            height=60,
            **kwargs
        )
        self.pack_propagate(False)
        
        action = trade.get('action', 'N/A')
        is_buy = action == 'BUY'
        color = COLORS["accent_green"] if is_buy else COLORS["accent_red"]
        
        # Left indicator
        indicator = ctk.CTkFrame(self, width=4, corner_radius=2, fg_color=color)
        indicator.pack(side="left", fill="y", padx=(0, 12), pady=8)
        
        # Content
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True, pady=8)
        
        # Top row
        top = ctk.CTkFrame(content, fg_color="transparent")
        top.pack(fill="x")
        
        ctk.CTkLabel(
            top, 
            text=f"{action} {trade.get('ticker', 'N/A')}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["text_primary"]
        ).pack(side="left")
        
        status = trade.get('order_status', 'PENDING')
        status_color = COLORS["accent_green"] if status == "FILLED" else COLORS["accent_orange"]
        ctk.CTkLabel(
            top, 
            text=status,
            font=ctk.CTkFont(size=11),
            text_color=status_color
        ).pack(side="right", padx=12)
        
        # Bottom row
        bottom = ctk.CTkFrame(content, fg_color="transparent")
        bottom.pack(fill="x", pady=(4, 0))
        
        qty = trade.get('quantity', 0)
        price = trade.get('price', 0)
        ctk.CTkLabel(
            bottom,
            text=f"Qty: {qty} @ ${price:.2f}",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"]
        ).pack(side="left")
        
        time_str = trade.get('created_at', '')[:16] if trade.get('created_at') else ''
        ctk.CTkLabel(
            bottom,
            text=time_str,
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_secondary"]
        ).pack(side="right", padx=12)


class SettingsWindow(ctk.CTkToplevel):
    """Modern settings window with tabs."""
    
    def __init__(self, master, config: dict, on_save=None):
        super().__init__(master)
        
        self.config = config.copy()
        self.on_save = on_save
        
        self.title("⚙️ Settings")
        self.geometry("750x650")
        self.minsize(600, 500)
        
        # Make modal
        self.transient(master)
        self.grab_set()
        
        # Center on parent
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() - 750) // 2
        y = master.winfo_y() + (master.winfo_height() - 650) // 2
        self.geometry(f"+{x}+{y}")
        
        self._configure_grid()
        self._create_ui()
        self._load_values()
        
        # Bind escape to close
        self.bind("<Escape>", lambda e: self.destroy())
    
    def _configure_grid(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
    
    def _create_ui(self):
        # Main container
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=1)
        
        # Tabview
        self.tabview = ctk.CTkTabview(main, corner_radius=12)
        self.tabview.grid(row=0, column=0, sticky="nsew")
        
        # Create tabs
        self.tabview.add("🔗 IBKR Connection")
        self.tabview.add("📧 Email")
        self.tabview.add("🛡️ Risk Controls")
        self.tabview.add("⏰ Trading Hours")
        self.tabview.add("🔔 Notifications")
        
        self.entries = {}
        
        # IBKR Tab
        self._create_ibkr_tab()
        
        # Email Tab
        self._create_email_tab()
        
        # Risk Tab
        self._create_risk_tab()
        
        # Trading Hours Tab
        self._create_hours_tab()
        
        # Notifications Tab
        self._create_notifications_tab()
        
        # Buttons
        btn_frame = ctk.CTkFrame(main, fg_color="transparent")
        btn_frame.grid(row=1, column=0, sticky="ew", pady=(20, 0))
        
        ctk.CTkButton(
            btn_frame, text="Cancel", width=120,
            fg_color="gray", hover_color="#555",
            command=self.destroy
        ).pack(side="right", padx=5)
        
        ctk.CTkButton(
            btn_frame, text="💾 Save Settings", width=150,
            fg_color=COLORS["accent_green"], hover_color="#00b35c",
            command=self._save
        ).pack(side="right", padx=5)
        
        ctk.CTkButton(
            btn_frame, text="🔄 Test Connection", width=150,
            fg_color=COLORS["accent_blue"], hover_color="#2563eb",
            command=self._test_connection
        ).pack(side="left", padx=5)
    
    def _create_field(self, parent, label: str, key: str, show: str = None, row: int = 0):
        """Create a form field."""
        ctk.CTkLabel(
            parent, text=label, 
            font=ctk.CTkFont(size=13),
            anchor="w", width=180
        ).grid(row=row, column=0, sticky="w", pady=8)
        
        entry = ctk.CTkEntry(parent, width=300, show=show, corner_radius=8)
        entry.grid(row=row, column=1, sticky="ew", pady=8, padx=(10, 0))
        
        self.entries[key] = entry
        return entry
    
    def _create_ibkr_tab(self):
        tab = self.tabview.tab("🔗 IBKR Connection")
        tab.grid_columnconfigure(1, weight=1)
        
        # Info banner
        info = ctk.CTkFrame(tab, fg_color=COLORS["accent_blue"], corner_radius=10, height=50)
        info.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 20))
        info.grid_propagate(False)
        
        ctk.CTkLabel(
            info, 
            text="ℹ️ Make sure TWS or IB Gateway is running with API enabled",
            font=ctk.CTkFont(size=12)
        ).place(relx=0.5, rely=0.5, anchor="center")
        
        self._create_field(tab, "TWS Host:", "ibkr_host", row=1)
        self._create_field(tab, "TWS Port:", "ibkr_port", row=2)
        self._create_field(tab, "Client ID:", "ibkr_client_id", row=3)
        
        # Port help
        ctk.CTkLabel(
            tab, 
            text="Ports: 7497 (TWS Paper), 7496 (TWS Live), 4002 (Gateway Paper), 4001 (Gateway Live)",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_secondary"]
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(5, 0))
    
    def _create_email_tab(self):
        tab = self.tabview.tab("📧 Email")
        tab.grid_columnconfigure(1, weight=1)
        
        self._create_field(tab, "IMAP Host:", "email_host", row=0)
        self._create_field(tab, "IMAP Port:", "email_port", row=1)
        self._create_field(tab, "Email Username:", "email_user", row=2)
        self._create_field(tab, "Email Password:", "email_pass", show="•", row=3)
        self._create_field(tab, "Check Interval (sec):", "email_interval", row=4)
        self._create_field(tab, "Allowed Senders:", "allowed_senders", row=5)
        
        ctk.CTkLabel(
            tab,
            text="Tip: For Gmail, use App Password (not regular password)",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_secondary"]
        ).grid(row=6, column=0, columnspan=2, sticky="w", pady=(5, 0))
    
    def _create_risk_tab(self):
        tab = self.tabview.tab("🛡️ Risk Controls")
        tab.grid_columnconfigure(1, weight=1)
        
        self._create_field(tab, "Max Shares/Trade:", "max_shares", row=0)
        self._create_field(tab, "Max Notional ($):", "max_notional", row=1)
        self._create_field(tab, "Slippage Tolerance (%):", "slippage_pct", row=2)
        self._create_field(tab, "Duplicate Window (sec):", "duplicate_window", row=3)
        
        # Switches
        self.slippage_switch = ctk.CTkSwitch(tab, text="Enable Slippage Guard", onvalue=True, offvalue=False)
        self.slippage_switch.grid(row=4, column=0, columnspan=2, sticky="w", pady=15)
    
    def _create_hours_tab(self):
        tab = self.tabview.tab("⏰ Trading Hours")
        tab.grid_columnconfigure(1, weight=1)
        
        self._create_field(tab, "Start Time (EST):", "trading_start", row=0)
        self._create_field(tab, "End Time (EST):", "trading_end", row=1)
        
        ctk.CTkLabel(tab, text="Trading Days:", font=ctk.CTkFont(size=13)).grid(row=2, column=0, sticky="w", pady=(20, 10))
        
        days_frame = ctk.CTkFrame(tab, fg_color="transparent")
        days_frame.grid(row=3, column=0, columnspan=2, sticky="w")
        
        self.day_vars = {}
        for day in ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]:
            var = ctk.BooleanVar(value=day not in ["SAT", "SUN"])
            cb = ctk.CTkCheckBox(days_frame, text=day, variable=var, width=60)
            cb.pack(side="left", padx=5)
            self.day_vars[day] = var
    
    def _create_notifications_tab(self):
        tab = self.tabview.tab("🔔 Notifications")
        tab.grid_columnconfigure(1, weight=1)
        
        self._create_field(tab, "Alert Email:", "notify_email", row=0)
        self._create_field(tab, "Webhook URL:", "webhook_url", row=1)
        self._create_field(tab, "SMTP Host:", "smtp_host", row=2)
        self._create_field(tab, "SMTP Port:", "smtp_port", row=3)
    
    def _load_values(self):
        """Load config values into entries."""
        defaults = {
            "ibkr_host": "127.0.0.1",
            "ibkr_port": "7497",
            "ibkr_client_id": "1",
            "email_host": "imap.gmail.com",
            "email_port": "993",
            "email_user": "",
            "email_pass": "",
            "email_interval": "5",
            "allowed_senders": "DayTraderRockStar",
            "max_shares": "1000",
            "max_notional": "50000",
            "slippage_pct": "2.0",
            "duplicate_window": "60",
            "trading_start": "09:30",
            "trading_end": "16:00",
            "notify_email": "",
            "webhook_url": "",
            "smtp_host": "",
            "smtp_port": "587"
        }
        
        for key, default in defaults.items():
            if key in self.entries:
                value = self.config.get(key, default)
                self.entries[key].insert(0, str(value))
    
    def _save(self):
        """Save settings."""
        for key, entry in self.entries.items():
            self.config[key] = entry.get()
        
        # Save trading days
        self.config["trading_days"] = [d for d, v in self.day_vars.items() if v.get()]
        
        # Save slippage switch
        self.config["slippage_enabled"] = self.slippage_switch.get()
        
        # Save to file
        config_path = "config/settings.json"
        with open(config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
        
        if self.on_save:
            self.on_save(self.config)
        
        self.destroy()
    
    def _test_connection(self):
        """Test IBKR connection."""
        from src.ibkr_client import IBKRClient, IB_AVAILABLE
        
        if not IB_AVAILABLE:
            self._show_message("ib_insync not installed", "error")
            return
        
        host = self.entries["ibkr_host"].get()
        port = int(self.entries["ibkr_port"].get() or "7497")
        client_id = int(self.entries["ibkr_client_id"].get() or "1")
        
        try:
            client = IBKRClient(host=host, port=port, client_id=client_id)
            success, msg = client.connect()
            if success:
                client.disconnect()
                self._show_message("✅ Connected successfully!", "success")
            else:
                self._show_message(f"❌ {msg}", "error")
        except Exception as e:
            self._show_message(f"❌ {str(e)}", "error")
    
    def _show_message(self, msg: str, level: str):
        """Show a message dialog."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Connection Test")
        dialog.geometry("400x150")
        dialog.transient(self)
        dialog.grab_set()
        
        color = COLORS["accent_green"] if level == "success" else COLORS["accent_red"]
        
        ctk.CTkLabel(
            dialog, text=msg,
            font=ctk.CTkFont(size=14),
            text_color=color,
            wraplength=350
        ).pack(expand=True)
        
        ctk.CTkButton(dialog, text="OK", command=dialog.destroy).pack(pady=20)


class AutoTraderApp(ctk.CTk):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        
        self.title("📧 Email-to-IBKR Auto-Trader")
        self.geometry("1500x900")
        self.minsize(1200, 700)
        
        # Allow full resizing
        self.resizable(True, True)
        
        # Configure dark theme
        self.configure(fg_color=COLORS["bg_dark"])
        
        # Load config
        self.config = self._load_config()
        
        # State
        self.is_trading = False
        self.is_connected = False
        self.ibkr_client = None
        self.email_monitor = None
        self.trades = []
        self.start_time = None
        
        # Build UI
        self._configure_grid()
        self._create_ui()
        
        # Start clock
        self._update_clock()
        self._update_uptime()
    
    def _load_config(self) -> dict:
        """Load configuration from file."""
        config_path = "config/settings.json"
        if os.path.exists(config_path):
            with open(config_path) as f:
                return json.load(f)
        return {}
    
    def _configure_grid(self):
        """Configure main grid layout."""
        self.grid_columnconfigure(0, weight=0, minsize=300)  # Sidebar
        self.grid_columnconfigure(1, weight=1)  # Main content
        self.grid_rowconfigure(0, weight=1)
    
    def _create_ui(self):
        """Create the main UI."""
        self._create_sidebar()
        self._create_main_content()
    
    def _create_sidebar(self):
        """Create the sidebar."""
        sidebar = ctk.CTkFrame(
            self, 
            width=300, 
            corner_radius=0,
            fg_color=COLORS["bg_card"]
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(3, weight=1)
        
        # Logo section
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=30)
        
        ctk.CTkLabel(
            logo_frame, 
            text="📈",
            font=ctk.CTkFont(size=50)
        ).pack()
        
        ctk.CTkLabel(
            logo_frame,
            text="IBKR Auto-Trader",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS["text_primary"]
        ).pack(pady=(5, 0))
        
        ctk.CTkLabel(
            logo_frame,
            text="Email Signal Trading",
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_secondary"]
        ).pack()
        
        # Status section
        status_card = ModernCard(sidebar, title="System Status", icon="🔌")
        status_card.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 15))
        
        status_content = ctk.CTkFrame(status_card, fg_color="transparent")
        status_content.pack(fill="x", padx=16, pady=(0, 16))
        
        self.trading_status = AnimatedStatusDot(status_content, "Trading")
        self.trading_status.pack(anchor="w", pady=4)
        
        self.ibkr_status = AnimatedStatusDot(status_content, "IBKR TWS")
        self.ibkr_status.pack(anchor="w", pady=4)
        
        self.email_status = AnimatedStatusDot(status_content, "Email Monitor")
        self.email_status.pack(anchor="w", pady=4)
        
        self.kill_status = AnimatedStatusDot(status_content, "Kill Switch")
        self.kill_status.pack(anchor="w", pady=4)
        
        # Action buttons
        btn_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        btn_frame.grid(row=2, column=0, sticky="ew", padx=15)
        
        self.connect_btn = GlowingButton(
            btn_frame,
            text="🔗 Connect to TWS",
            height=45,
            corner_radius=10,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLORS["accent_blue"],
            hover_color="#2563eb",
            glow_color=COLORS["accent_blue"],
            command=self._toggle_connection
        )
        self.connect_btn.pack(fill="x", pady=5)
        
        self.start_btn = GlowingButton(
            btn_frame,
            text="▶ Start Trading",
            height=45,
            corner_radius=10,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLORS["accent_green"],
            hover_color="#00b35c",
            glow_color=COLORS["accent_green"],
            command=self._toggle_trading
        )
        self.start_btn.pack(fill="x", pady=5)
        
        self.kill_btn = GlowingButton(
            btn_frame,
            text="🛑 Kill Switch",
            height=45,
            corner_radius=10,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLORS["accent_red"],
            hover_color="#d63447",
            glow_color=COLORS["accent_red"],
            command=self._toggle_kill_switch
        )
        self.kill_btn.pack(fill="x", pady=5)
        
        ctk.CTkButton(
            btn_frame,
            text="⚙️ Settings",
            height=40,
            corner_radius=10,
            fg_color=COLORS["bg_card_hover"],
            hover_color=COLORS["border"],
            command=self._open_settings
        ).pack(fill="x", pady=5)
        
        # Spacer
        spacer = ctk.CTkFrame(sidebar, fg_color="transparent")
        spacer.grid(row=3, column=0, sticky="nsew")
        
        # Clock section
        clock_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        clock_frame.grid(row=4, column=0, sticky="ew", padx=20, pady=30)
        
        self.clock_label = ctk.CTkLabel(
            clock_frame,
            text="00:00:00",
            font=ctk.CTkFont(size=36, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        self.clock_label.pack()
        
        self.date_label = ctk.CTkLabel(
            clock_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"]
        )
        self.date_label.pack()
    
    def _create_main_content(self):
        """Create the main content area."""
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        main.grid_columnconfigure(0, weight=1)
        main.grid_columnconfigure(1, weight=1)
        main.grid_rowconfigure(1, weight=1)
        
        # Stats row
        stats_frame = ctk.CTkFrame(main, fg_color="transparent")
        stats_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 20))
        stats_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        self.stat_total = StatCard(stats_frame, "Total Trades", "0", "📊", COLORS["accent_blue"])
        self.stat_total.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        self.stat_buys = StatCard(stats_frame, "Buy Orders", "0", "📈", COLORS["accent_green"])
        self.stat_buys.grid(row=0, column=1, sticky="ew", padx=10)
        
        self.stat_sells = StatCard(stats_frame, "Sell Orders", "0", "📉", COLORS["accent_red"])
        self.stat_sells.grid(row=0, column=2, sticky="ew", padx=10)
        
        self.stat_uptime = StatCard(stats_frame, "Uptime", "00:00:00", "⏱️", COLORS["accent_purple"])
        self.stat_uptime.grid(row=0, column=3, sticky="ew", padx=(10, 0))
        
        # Activity Log
        log_card = ModernCard(main, title="Activity Log", icon="📋")
        log_card.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        log_card.grid_rowconfigure(0, weight=1)
        log_card.grid_columnconfigure(0, weight=1)
        
        self.log_text = ctk.CTkTextbox(
            log_card,
            font=ctk.CTkFont(family="Consolas", size=12),
            fg_color=COLORS["bg_dark"],
            corner_radius=10,
            wrap="word"
        )
        self.log_text.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.log_text.configure(state="disabled")
        
        # Trade History
        trades_card = ModernCard(main, title="Recent Trades", icon="📈")
        trades_card.grid(row=1, column=1, sticky="nsew", padx=(10, 0))
        
        self.trades_scroll = ctk.CTkScrollableFrame(
            trades_card,
            fg_color="transparent",
            corner_radius=0
        )
        self.trades_scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        
        self.trade_widgets = []
        
        # Add welcome message
        self._log("Welcome to IBKR Auto-Trader!", "SUCCESS")
        self._log("Configure settings and connect to TWS to start trading.", "INFO")
    
    def _log(self, message: str, level: str = "INFO"):
        """Add message to activity log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        icons = {"INFO": "ℹ️", "SUCCESS": "✅", "ERROR": "❌", "WARNING": "⚠️", "TRADE": "💹"}
        icon = icons.get(level, "")
        
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{timestamp}] {icon} {message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")
        
        logger.info(f"[{level}] {message}")
    
    def _update_clock(self):
        """Update clock display."""
        now = datetime.now()
        self.clock_label.configure(text=now.strftime("%H:%M:%S"))
        self.date_label.configure(text=now.strftime("%A, %B %d, %Y"))
        self.after(1000, self._update_clock)
    
    def _update_uptime(self):
        """Update uptime display."""
        if self.start_time and self.is_trading:
            delta = datetime.now() - self.start_time
            hours, remainder = divmod(int(delta.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            self.stat_uptime.update_value(f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        self.after(1000, self._update_uptime)
    
    def _toggle_connection(self):
        """Toggle IBKR connection."""
        if self.is_connected:
            self._disconnect_ibkr()
        else:
            self._connect_ibkr()
    
    def _connect_ibkr(self):
        """Connect to IBKR TWS."""
        from src.ibkr_client import IBKRClient, IB_AVAILABLE
        
        if not IB_AVAILABLE:
            self._log("ib_insync not installed. Run: pip install ib_insync", "ERROR")
            return
        
        host = self.config.get("ibkr_host", "127.0.0.1")
        port = int(self.config.get("ibkr_port", "7497"))
        client_id = int(self.config.get("ibkr_client_id", "1"))
        
        self._log(f"Connecting to TWS at {host}:{port}...", "INFO")
        
        def connect_thread():
            try:
                self.ibkr_client = IBKRClient(
                    host=host,
                    port=port,
                    client_id=client_id,
                    on_connected=lambda: self.after(0, self._on_ibkr_connected),
                    on_disconnected=lambda: self.after(0, self._on_ibkr_disconnected)
                )
                success, msg = self.ibkr_client.connect()
                if not success:
                    self.after(0, lambda: self._log(f"Connection failed: {msg}", "ERROR"))
            except Exception as e:
                self.after(0, lambda: self._log(f"Connection error: {e}", "ERROR"))
        
        threading.Thread(target=connect_thread, daemon=True).start()
    
    def _on_ibkr_connected(self):
        """Handle IBKR connection."""
        self.is_connected = True
        self.connect_btn.configure(text="🔌 Disconnect", fg_color=COLORS["accent_orange"])
        self.ibkr_status.set_active(True, "IBKR: Connected")
        self._log("Connected to IBKR TWS!", "SUCCESS")
    
    def _on_ibkr_disconnected(self):
        """Handle IBKR disconnection."""
        self.is_connected = False
        self.connect_btn.configure(text="🔗 Connect to TWS", fg_color=COLORS["accent_blue"])
        self.ibkr_status.set_active(False, "IBKR: Disconnected")
        self._log("Disconnected from IBKR TWS", "WARNING")
    
    def _disconnect_ibkr(self):
        """Disconnect from IBKR."""
        if self.ibkr_client:
            self.ibkr_client.disconnect()
            self.ibkr_client = None
        self._on_ibkr_disconnected()
    
    def _toggle_trading(self):
        """Toggle trading on/off."""
        if self.is_trading:
            self._stop_trading()
        else:
            self._start_trading()
    
    def _start_trading(self):
        """Start the trading system."""
        if not self.is_connected:
            self._log("Connect to IBKR TWS first!", "ERROR")
            return
        
        self.is_trading = True
        self.start_time = datetime.now()
        self.start_btn.configure(text="⏹ Stop Trading", fg_color=COLORS["accent_red"])
        self.trading_status.set_active(True, "Trading: Active")
        self._log("Trading system started!", "SUCCESS")
        
        # Start email monitor
        self._start_email_monitor()
    
    def _stop_trading(self):
        """Stop the trading system."""
        self.is_trading = False
        self.start_btn.configure(text="▶ Start Trading", fg_color=COLORS["accent_green"])
        self.trading_status.set_active(False, "Trading: Stopped")
        self._log("Trading system stopped", "WARNING")
        
        if self.email_monitor:
            self.email_monitor.stop()
            self.email_status.set_active(False, "Email: Stopped")
    
    def _start_email_monitor(self):
        """Start the email monitor."""
        from src.email_monitor import EmailMonitor
        from src.email_parser import ParsedTrade
        
        self.email_monitor = EmailMonitor(
            imap_host=self.config.get("email_host", "imap.gmail.com"),
            imap_port=int(self.config.get("email_port", "993")),
            username=self.config.get("email_user", ""),
            password=self.config.get("email_pass", ""),
            check_interval=int(self.config.get("email_interval", "5")),
            allowed_senders=self.config.get("allowed_senders", "DayTraderRockStar").split(","),
            on_trade_signal=self._on_trade_signal,
            on_error=lambda e: self.after(0, lambda: self._log(str(e), "ERROR")),
            on_status_change=lambda s: self.after(0, lambda: self._log(s, "INFO"))
        )
        
        self.email_monitor.start()
        self.email_status.set_active(True, "Email: Monitoring")
    
    def _on_trade_signal(self, trade):
        """Handle incoming trade signal."""
        self.after(0, lambda: self._process_trade(trade))
    
    def _process_trade(self, trade):
        """Process a trade signal."""
        self._log(f"Trade signal: {trade}", "TRADE")
        
        if not self.ibkr_client or not self.is_connected:
            self._log("Not connected to IBKR - trade not executed", "ERROR")
            return
        
        # Execute trade
        action = trade.action.value
        result = self.ibkr_client.place_market_order(
            symbol=trade.ticker,
            action=action,
            quantity=trade.quantity
        )
        
        if result.success:
            self._log(f"Order placed: {result.order_id}", "SUCCESS")
            self._add_trade_to_list(trade, result)
        else:
            self._log(f"Order failed: {result.message}", "ERROR")
    
    def _add_trade_to_list(self, trade, result):
        """Add trade to the trade list."""
        trade_data = {
            "action": trade.action.value,
            "ticker": trade.ticker,
            "quantity": trade.quantity,
            "price": trade.price,
            "order_status": result.status,
            "created_at": datetime.now().isoformat()
        }
        
        self.trades.insert(0, trade_data)
        
        # Update UI
        widget = TradeListItem(self.trades_scroll, trade_data)
        widget.pack(fill="x", pady=5, before=self.trade_widgets[0] if self.trade_widgets else None)
        self.trade_widgets.insert(0, widget)
        
        # Update stats
        total = len(self.trades)
        buys = sum(1 for t in self.trades if t["action"] == "BUY")
        sells = total - buys
        
        self.stat_total.update_value(str(total))
        self.stat_buys.update_value(str(buys))
        self.stat_sells.update_value(str(sells))
    
    def _toggle_kill_switch(self):
        """Toggle kill switch."""
        # For now, just stop trading
        if self.is_trading:
            self._stop_trading()
            self.kill_status.set_active(True, "Kill Switch: ON")
            self._log("🛑 KILL SWITCH ACTIVATED - All trading halted!", "ERROR")
        else:
            self.kill_status.set_active(False, "Kill Switch: OFF")
    
    def _open_settings(self):
        """Open settings window."""
        SettingsWindow(self, self.config, on_save=self._on_settings_save)
    
    def _on_settings_save(self, new_config):
        """Handle settings save."""
        self.config = new_config
        self._log("Settings saved successfully", "SUCCESS")


def main():
    app = AutoTraderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
