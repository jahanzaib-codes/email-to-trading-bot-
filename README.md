<<<<<<< HEAD
# 📧 Email-to-Raymond James Auto-Trader

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://docker.com)
[![License](https://img.shields.io/badge/License-Proprietary-red.svg)]()

> 🚨 **WARNING**: This system executes REAL trades with REAL money. Use with extreme caution. All risk controls are mandatory.

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Email Formats](#email-formats)
- [Architecture](#architecture)
- [Installation](#installation)
- [Configuration](#configuration)
- [Deployment](#deployment)
- [Risk Controls](#risk-controls)
- [API Reference](#api-reference)
- [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

A **production-grade automated trading system** that:

1. 📬 Monitors a dedicated email inbox **24/7** in near real-time
2. ✅ Validates sender and parses structured trade signals
3. 📊 Extracts trade instructions (BUY/SELL, quantity, ticker, price, timestamp)
4. 🔒 Runs comprehensive safety and risk checks
5. 🔐 Authenticates with Raymond James using **automated SMS OTP retrieval**
6. 📈 Submits **MARKET orders** to Raymond James via API
7. 📝 Logs all actions and sends execution/failure notifications

---

## ✨ Features

### Core Functionality
- **Real-time Email Monitoring** - IMAP-based continuous inbox monitoring
- **Multi-Format Parsing** - Supports stocks and options trading formats
- **Market Order Execution** - All trades placed as MARKET orders for guaranteed fills
- **Automated OTP Handling** - Fully unattended SMS-based authentication

### Safety & Risk Management
- 🛑 **Global Kill Switch** - Immediately disable all trading
- 📊 **Position Limits** - Maximum shares per trade and notional value limits
- 🔄 **Duplicate Prevention** - Message-ID and content hash tracking
- ⏰ **Trading Hours Enforcement** - Configurable market hours
- 📉 **Slippage Guard** - Optional live price vs email price comparison
- ❌ **Fail-Safe Default** - Any ambiguity = NO TRADE

### Logging & Notifications
- 📝 Structured logging with rotation
- 📧 Email notifications for trade confirmations/failures
- 🔔 Webhook support for messaging platforms
- 🔐 Secure authentication logging (no OTP values exposed)

---

## 📧 Email Formats

### Stock Trading Formats

The system recognizes the following **stock trading** email patterns:

#### Format 1: Simple SOLD
```
Subject: SOLD IRWD 200 @ 5.64 +$185.96
Body: DayTraderRockStar: SOLD IRWD 200 @ 5.64 +$185.96
```
**Parsed As:** SELL 200 shares of IRWD

#### Format 2: First Position BOUGHT
```
Subject: First Position BOUGHT 70 DRS @ 34.68 12:08:33 1.00 U2359
Body: DayTraderRockStar: First Position BOUGHT 70 DRS @ 34.68 12:08:33 1.00 U2359
```
**Parsed As:** BUY 70 shares of DRS

#### Format 3: Added to Position
```
Subject: added to position BOUGHT 100 PSKY @ 13.795 09:41:15 1.00 U235 Total 200 @ 13.87
Body: DayTraderRockStar: added to position BOUGHT 100 PSKY @ 13.795 09:41:15 1.00 U235 Total 200 @ 13.87
```
**Parsed As:** BUY 100 shares of PSKY

### Options Trading Formats

#### Options SOLD
```
Subject: SOLD 1 SPY Jan0526 684 CALL @ 3.83 +$304.02 Profit 09:31:05 1.05 U2359
Body: DayTraderRockStar: SOLD 1 SPY Jan0526 684 CALL @ 3.83 +$304.02 Profit 09:31:05 1.05 U2359
```
**Parsed As:** SELL 1 SPY Jan05'26 684 CALL option

### Signal Keywords
| Email Keyword | Trade Action |
|---------------|--------------|
| `BOUGHT` | BUY (Market Order) |
| `SOLD` | SELL (Market Order) |

> ⚠️ **Note:** The price in the email is for **logging and validation only**. All orders are executed as MARKET orders.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    EMAIL AUTO-TRADER SYSTEM                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │ Email Inbox  │───▶│ Email Parser │───▶│ Risk Engine  │       │
│  │   Monitor    │    │   Module     │    │   Checks     │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│         │                   │                   │                │
│         ▼                   ▼                   ▼                │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │   Sender     │    │   Signal     │    │   Kill       │       │
│  │  Validation  │    │  Extraction  │    │   Switch     │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│                                                 │                │
│                                                 ▼                │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                 RAYMOND JAMES INTEGRATION                 │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐          │   │
│  │  │ SMS OTP    │  │  Session   │  │  Order     │          │   │
│  │  │ Retrieval  │  │  Manager   │  │  Executor  │          │   │
│  │  └────────────┘  └────────────┘  └────────────┘          │   │
│  └──────────────────────────────────────────────────────────┘   │
│                             │                                    │
│                             ▼                                    │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │   Logging    │    │Notifications │    │   Database   │       │
│  │   System     │    │   Engine     │    │   (Trades)   │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Installation

### Prerequisites

- Python 3.9+
- Docker & Docker Compose (recommended)
- Raymond James API credentials
- SMS receiving capability (Twilio, etc.)
- SMTP email credentials

### Quick Start

```bash
# Clone the repository
git clone https://github.com/jahanzaib-codes/email-to-trading-bot-.git
cd rj-auto-trader

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# OR
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Configure your settings (see Configuration section)
nano .env

# Run the application
python main.py
```

### Docker Installation (Recommended)

```bash
# Build the Docker image
docker build -t rj-auto-trader .

# Run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f
```

---

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# ===== EMAIL CONFIGURATION =====
EMAIL_IMAP_HOST=imap.gmail.com
EMAIL_IMAP_PORT=993
EMAIL_USERNAME=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
EMAIL_CHECK_INTERVAL=5
ALLOWED_SENDERS=DayTraderRockStar

# ===== RAYMOND JAMES API =====
RJ_API_BASE_URL=https://api.raymondjames.com
RJ_USERNAME=your-username
RJ_PASSWORD=your-encrypted-password
RJ_ACCOUNT_ID=your-account-id

# ===== SMS OTP CONFIGURATION =====
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=+1234567890

# ===== RISK CONTROLS =====
KILL_SWITCH_ENABLED=false
MAX_SHARES_PER_TRADE=1000
MAX_NOTIONAL_VALUE=50000
SLIPPAGE_GUARD_ENABLED=true
SLIPPAGE_TOLERANCE_PERCENT=2.0

# ===== TRADING HOURS (EST) =====
TRADING_START_TIME=09:30
TRADING_END_TIME=16:00
TRADING_DAYS=MON,TUE,WED,THU,FRI

# ===== NOTIFICATIONS =====
NOTIFY_EMAIL=alerts@yourdomain.com
WEBHOOK_URL=https://hooks.slack.com/your-webhook

# ===== LOGGING =====
LOG_LEVEL=INFO
LOG_ROTATION_SIZE=10MB
LOG_RETENTION_DAYS=30
```

---

## 🐳 Deployment

### Docker Compose (Production)

```yaml
# docker-compose.yml
version: '3.8'

services:
  auto-trader:
    build: .
    container_name: rj-auto-trader
    restart: always
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./data:/app/data
    healthcheck:
      test: ["CMD", "python", "healthcheck.py"]
      interval: 30s
      timeout: 10s
      retries: 3

  redis:
    image: redis:alpine
    container_name: rj-redis
    restart: always
    volumes:
      - redis-data:/data

volumes:
  redis-data:
```

### Linux VPS Deployment

```bash
# 1. Update system
sudo apt update && sudo apt upgrade -y

# 2. Install Docker
curl -fsSL https://get.docker.com | sh

# 3. Deploy application
docker-compose up -d

# 4. Enable auto-start on boot
sudo systemctl enable docker

# 5. Setup monitoring (optional)
docker-compose -f monitoring.yml up -d
```

---

## 🛡️ Risk Controls

### Kill Switch

```python
# Immediately disable all trading
curl -X POST http://localhost:8080/api/kill-switch/enable

# Re-enable trading
curl -X POST http://localhost:8080/api/kill-switch/disable
```

### Risk Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `MAX_SHARES_PER_TRADE` | Maximum shares per single trade | 1000 |
| `MAX_NOTIONAL_VALUE` | Maximum dollar value per trade | $50,000 |
| `SLIPPAGE_TOLERANCE` | Max diff from email price | 2% |
| `DUPLICATE_WINDOW` | Time window for duplicate check | 60 seconds |

### Fail-Safe Behavior

The system will **NOT TRADE** when:
- ❌ Kill switch is enabled
- ❌ Email format cannot be parsed
- ❌ Sender is not in whitelist
- ❌ Trade exceeds position limits
- ❌ Authentication fails
- ❌ Outside trading hours
- ❌ Duplicate trade detected
- ❌ Any ambiguity in the signal

---

## 📡 API Reference

### Health Check
```
GET /api/health
```

### Trading Status
```
GET /api/status
Response: { "trading_enabled": true, "session_active": true, "last_trade": "..." }
```

### Kill Switch
```
POST /api/kill-switch/enable
POST /api/kill-switch/disable
GET /api/kill-switch/status
```

### Trade History
```
GET /api/trades?limit=50
GET /api/trades/{trade_id}
```

---

## 🔧 Troubleshooting

### Common Issues

#### Email Not Being Detected
- Check IMAP settings and app passwords
- Verify allowed sender configuration
- Check email polling interval

#### OTP Retrieval Failing
- Verify SMS provider credentials
- Check phone number format
- Ensure SMS webhook is accessible

#### Order Execution Failing
- Verify Raymond James credentials
- Check account permissions
- Review trading hours configuration

### Log Locations

```
logs/
├── app.log           # Main application log
├── trades.log        # Trade execution log
├── auth.log          # Authentication events
└── errors.log        # Error-only log
```

---

## 📄 License

This software is proprietary. Unauthorized distribution or use is prohibited.

---

## ⚠️ Disclaimer

**This system places REAL trades with REAL money.** 

- Always test thoroughly in a paper trading environment first
- Start with minimal position sizes
- Monitor the system closely during initial deployment
- Maintain manual oversight at all times
- The developers are not responsible for any financial losses

---

## 📞 Support

For technical support, contact: [Jahanzaibchanna70@gmail.com](mailto:support@yourdomain.com)

---

*Last Updated: January 2026*
=======
# email-to-trading-bot-
A production-grade automated trading system that executes Raymond James market orders from real-time email trade signals with automated SMS OTP handling and robust risk management.
>>>>>>> eb156d5392fc3947a7ebc03d6314d6ae137c5ef9
