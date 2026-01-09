# ⚡ Polymarket "Last Second" Sniper Bot

A high-frequency trading bot for Polymarket that exploits last-second arbitrage opportunities on 15-minute expiration markets.

## 🎯 Strategy

This bot waits for the literal last second before a market settles and detects assets **guaranteed** to settle at $1.00 but trading at $0.98-0.99 due to panic selling or liquidity gaps.

- **Risk**: Near zero (latency arbitrage)
- **Target**: 15-minute Bitcoin/Ethereum markets
- **Profit**: Pick up free money in the final second

## ⚡ Quick Start (3 Schritte)

```bash
# 1. Dependencies installieren
pip install -r requirements.txt

# 2. Konfiguration erstellen
cp .env.example .env
# → .env mit deinen API Keys bearbeiten

# 3. Bot starten (DRY_RUN mode - sicher!)
python approve.py        # Einmalig: USDC freigeben
python auto_sniper.py    # Vollautomatischer Bot
```

**Das war's!** Der Bot scannt jetzt automatisch nach Markets und simuliert Trades. Für echtes Trading: Setze `DRY_RUN=False` in der `.env` Datei.

---

## ⚠️ Disclaimer

**This bot trades real money on Polymarket.**

- Always test in DRY_RUN mode first
- Start with $1 test trades
- Understand the risks involved
- This is for educational purposes only
- No guarantees of profit

## 🏗️ Requirements

- Python 3.10 or higher
- A Polymarket account with API access
- A Polygon wallet with:
  - USDC for trading
  - MATIC for gas fees
- Basic understanding of cryptocurrency trading

## 📦 Installation

### 1. Clone this repository

```bash
git clone <your-repo-url>
cd Polymarket-sniper
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

Or install manually:

```bash
pip install asyncio aiohttp websockets python-dotenv py-clob-client pytz
```

### 3. Set up your environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:

```env
PRIVATE_KEY=0x...  # Your Polygon wallet private key
POLYGON_CHAIN_ID=137
CLOB_API_KEY=...   # From Polymarket Settings → API
CLOB_SECRET=...
CLOB_PASSPHRASE=...
DRY_RUN=True       # Set to False for real trading
TRADE_SIZE=1       # Start with 1 share for testing
```

**🔐 Security Note:** Never commit your `.env` file! It's already in `.gitignore`.

### 4. Get your API keys

1. Go to [Polymarket](https://polymarket.com)
2. Navigate to **Settings → API**
3. Create new API credentials
4. Copy `API Key`, `Secret`, and `Passphrase` to your `.env` file

### 5. Export your wallet private key

**From MetaMask:**
1. Open MetaMask
2. Click the three dots → Account Details
3. Click "Export Private Key"
4. Enter your password
5. Copy the private key to your `.env` file (add `0x` prefix if not present)

**⚠️ CRITICAL:** Keep your private key secret! Anyone with this key can access your funds.

## 🚀 Usage

Es gibt **zwei Methoden** den Bot zu nutzen:

### ⚡ Methode 1: VOLLAUTOMATISCH (Empfohlen!)

**Nur eine Datei starten - alles läuft automatisch!**

Der Bot scannt automatisch nach Markets und führt Trades automatisch aus. Perfekt zum "Set and Forget"!

#### Step 1: Approve USDC (Einmalig)

```bash
python approve.py
```

#### Step 2: Starte den Auto-Bot

```bash
python auto_sniper.py
```

**Das war's!** Der Bot macht jetzt automatisch:
- ✅ Scannt alle 60 Sekunden nach neuen Markets
- ✅ Startet automatisch Sniper für jeden gefundenen Market
- ✅ Überwacht mehrere Markets gleichzeitig
- ✅ Führt Trades in der letzten Sekunde aus
- ✅ Sucht danach automatisch nach neuen Markets

**Ausgabe:**
```
🤖 VOLLAUTOMATISCHER POLYMARKET SNIPER
💰 Modus: DRY RUN (Keine echten Trades)
📊 Zielpreis: $0.99
📦 Trade Größe: 1 Shares

🔍 Scan #1 - 10:05:30 ET
   ✅ 2 neue Market(s) gefunden
   🎯 Sniper gestartet für: Bitcoin Up or Down 10:15-10:30

🎯 SNIPER GESTARTET
📊 Market: Bitcoin Up or Down 10:15-10:30
⏰ Endet: 10:30:00 ET
⏳  89.5s | YES: $0.9850 | NO: $0.0250 | Win: YES

🎯 SNIPE CHANCE!
   Seite: YES
   Preis: $0.9850
💰 DRY RUN - WÜRDE KAUFEN:
   Erwarteter Gewinn: $0.15
✅ Trade ausgeführt!
```

#### Live Trading aktivieren:

Bearbeite `.env`:
```env
DRY_RUN=False   # Aktiviert echte Trades
TRADE_SIZE=1    # Start mit 1$ Test
```

---

### 📋 Methode 2: Manuell (Für mehr Kontrolle)

Falls du Markets manuell auswählen möchtest:

#### Step 1: Approve USDC Spending (One-time setup)

```bash
python approve.py
```

#### Step 2: Find Active Markets

```bash
python scanner.py
```

#### Step 3: Configure the Sniper

Kopiere die Werte von `scanner.py` in `sniper.py`:

```python
CONDITION_ID = '0x1234567890abcdef...'
YES_TOKEN_ID = '0xabcdef1234567890...'
NO_TOKEN_ID = '0x9876543210fedcba...'
END_TIME = '2024-01-15T10:15:00-05:00'
```

#### Step 4: Run Sniper

```bash
python sniper.py
```

## 📊 How It Works

### Architecture

**Vollautomatischer Modus (`auto_sniper.py`):**
```
┌──────────────────┐
│  auto_sniper.py  │ ← Eine Datei macht alles!
└──────────────────┘
        ↓
   [Scan Loop alle 60s]
        ↓
   Find 15-min markets
        ↓
   Start Sniper(s) parallel
        ↓
   WebSocket ← Live order book
        ↓
   Wait until final second
        ↓
   Execute Fill-or-Kill order
        ↓
   Return to scan loop
```

**Manueller Modus:**
```
┌─────────────┐
│ scanner.py  │ → Find markets (manual)
└─────────────┘
       ↓
┌─────────────┐
│ sniper.py   │ → Monitor one market
└─────────────┘
       ↓
   WebSocket ← Stream live data
       ↓
   Execute trade
```

### The Timing Window

The bot executes when:
- Time remaining ≤ 1 second
- Winning side price < $0.99
- Outcome is virtually certain

This minimizes risk while maximizing the probability of a profitable trade.

### Safety Features

1. **Dry-Run Mode**: Test without risking money
2. **Fill-or-Kill Orders**: Either fills completely or cancels (no partial fills)
3. **Price Validation**: Only buys below target price
4. **Time Validation**: Only executes in the final second
5. **Side Detection**: Automatically determines winning side based on price

## 🔧 Configuration Options

### Environment Variables (`.env`)

| Variable | Description | Required |
|----------|-------------|----------|
| `PRIVATE_KEY` | Your Polygon wallet private key | ✅ Yes |
| `POLYGON_CHAIN_ID` | Network ID (137 for mainnet) | ✅ Yes |
| `CLOB_API_KEY` | Polymarket API key | ✅ Yes |
| `CLOB_SECRET` | Polymarket API secret | ✅ Yes |
| `CLOB_PASSPHRASE` | Polymarket API passphrase | ✅ Yes |
| `DRY_RUN` | Enable/disable dry-run mode | No (default: True) |
| `TRADE_SIZE` | Number of shares per trade | No (default: 1) |

### Script Configuration (`sniper.py`)

| Variable | Description | Default |
|----------|-------------|---------|
| `CONDITION_ID` | Market condition ID from scanner | Required |
| `YES_TOKEN_ID` | YES token ID from scanner | Required |
| `NO_TOKEN_ID` | NO token ID from scanner | Required |
| `END_TIME` | Market expiration time | Required |
| `TARGET_PRICE` | Maximum price willing to pay | $0.99 |
| `SNIPE_WINDOW` | Execute when N seconds remain | 1 second |

## 🐛 Troubleshooting

### "PRIVATE_KEY not found in .env file"
- Make sure you created `.env` (not just `.env.example`)
- Ensure your private key starts with `0x`

### "API Error: Status 403"
- Check your Polymarket API credentials
- Ensure API access is enabled in your Polymarket account

### "No active markets found"
- These markets run every 15 minutes (:00, :15, :30, :45)
- Try running during active trading hours (US market hours)
- Markets may not be available 24/7

### "WebSocket connection failed"
- Check your internet connection
- Polymarket WebSocket may be temporarily down
- Try again in a few minutes

### Trade executes but fails
- Ensure you have enough USDC in your wallet
- Ensure you have MATIC for gas fees
- Check that you ran `approve.py` successfully
- Market may have expired between detection and execution

## 📈 Performance Tips

1. **Run on a VPS**: Lower latency = better execution
2. **Start small**: Test with $1 trades first
3. **Monitor gas prices**: High gas can eat into profits
4. **Run multiple markets**: Scale by running on multiple markets
5. **Adjust timing**: Experiment with `SNIPE_WINDOW` for your latency

## 🔒 Security Best Practices

1. **Never share your `.env` file**
2. **Use a dedicated trading wallet** with limited funds
3. **Don't commit private keys** to version control
4. **Use API key restrictions** if available
5. **Monitor your trades** regularly
6. **Start with small amounts** until you're comfortable

## 📚 File Structure

```
Polymarket-sniper/
├── README.md           # Diese Datei
├── requirements.txt    # Python dependencies
├── .env.example        # Konfiguration Template
├── .gitignore         # Git ignore rules
│
├── approve.py         # USDC Freigabe (einmalig ausführen)
│
├── auto_sniper.py     # ⚡ VOLLAUTOMATISCH - Empfohlen!
│                      # Scannt & tradet automatisch
│
├── scanner.py         # 📋 Manuell: Market Scanner
└── sniper.py          # 📋 Manuell: Single Market Sniper
```

**Welche Datei nutzen?**
- ✅ **Neu hier?** → Nutze `auto_sniper.py` (vollautomatisch)
- 🎯 **Mehr Kontrolle?** → Nutze `scanner.py` + `sniper.py` (manuell)

## 🤝 Contributing

This is an educational project. Feel free to:
- Report bugs
- Suggest improvements
- Share your results (without sharing private keys!)

## ⚖️ Legal

- This bot uses official Polymarket APIs
- You are responsible for your own trading decisions
- Understand the risks before trading with real money
- This is not financial advice
- Use at your own risk

## 📞 Support

If you encounter issues:

1. Check the troubleshooting section above
2. Ensure all dependencies are installed correctly
3. Verify your configuration is correct
4. Test in dry-run mode first

## 🎓 Learning Resources

- [Polymarket API Docs](https://docs.polymarket.com)
- [py-clob-client Documentation](https://github.com/Polymarket/py-clob-client)
- [Polygon Network](https://polygon.technology/)

---

**Built with** ❤️ **for educational purposes**

**Remember**: Always test in dry-run mode first, start with $1 trades, and never risk more than you can afford to lose.

Good luck! 🚀
