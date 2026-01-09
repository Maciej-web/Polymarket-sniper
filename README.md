# ⚡ Polymarket "Last Second" Sniper Bot

A high-frequency trading bot for Polymarket that exploits last-second arbitrage opportunities on 15-minute expiration markets.

## 🎯 Strategy

This bot waits for the literal last second before a market settles and detects assets **guaranteed** to settle at $1.00 but trading at $0.98-0.99 due to panic selling or liquidity gaps.

- **Risk**: Near zero (latency arbitrage)
- **Target**: 15-minute Bitcoin/Ethereum markets
- **Profit**: Pick up free money in the final second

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

### Step 1: Approve USDC Spending (One-time setup)

Before the bot can trade, you must authorize the Polymarket exchange to spend your USDC:

```bash
python approve.py
```

You only need to run this once. If successful, you'll see:

```
✅ SUCCESS!
🎯 Your wallet is now approved to trade on Polymarket
```

### Step 2: Find Active Markets

Run the scanner to find currently active 15-minute markets:

```bash
python scanner.py
```

This will output something like:

```
🎯 ACTIVE MARKET FOUND
📊 Question: Bitcoin Up or Down 10:00-10:15
⏰ Ends At: 10:15:00 ET
⏳ Time Remaining: 5.2 minutes

📋 COPY THIS TO sniper.py:
----------------------------------------------------------------------
CONDITION_ID = '0x1234567890abcdef...'
YES_TOKEN_ID = '0xabcdef1234567890...'
NO_TOKEN_ID = '0x9876543210fedcba...'
END_TIME = '2024-01-15T10:15:00-05:00'
----------------------------------------------------------------------
```

### Step 3: Configure the Sniper

Open `sniper.py` and paste the values from Step 2 into the configuration section:

```python
# CONFIGURATION - UPDATE THESE VALUES FROM scanner.py OUTPUT
CONDITION_ID = '0x1234567890abcdef...'  # Paste here
YES_TOKEN_ID = '0xabcdef1234567890...'  # Paste here
NO_TOKEN_ID = '0x9876543210fedcba...'   # Paste here
END_TIME = '2024-01-15T10:15:00-05:00'  # Paste here
```

### Step 4: Test in Dry-Run Mode

**ALWAYS test first with DRY_RUN enabled:**

```bash
python sniper.py
```

The bot will simulate trades without actually executing them. You should see:

```
🎯 SNIPER ACTIVATED
   Mode: DRY RUN
⏳ 45.2s | YES: $0.9850 | NO: $0.0250 | Winning: YES

🎯 DRY RUN - WOULD EXECUTE TRADE
   Side: YES
   Price: $0.9850
   Expected Profit: $0.15
```

### Step 5: Run with $1 Test Trade

Once dry-run looks good, test with real money but only $1:

1. Edit `.env`: Set `DRY_RUN=False` and `TRADE_SIZE=1`
2. Run: `python sniper.py`

This limits your risk to exactly **$1.00** while testing real execution and latency.

### Step 6: Scale Up (Optional)

Once you're confident:

1. Adjust `TRADE_SIZE` in `.env` to your desired size
2. Adjust `TARGET_PRICE` in `sniper.py` if needed (default: $0.99)
3. Run the bot before each market expiration

## 📊 How It Works

### Architecture

```
┌─────────────┐
│ scanner.py  │ → Find active 15-minute markets
└─────────────┘
       ↓
┌─────────────┐
│ sniper.py   │ → Monitor market in real-time
└─────────────┘
       ↓
   WebSocket ← Stream live order book data
       ↓
   Wait until final second
       ↓
   Execute Fill-or-Kill order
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
├── README.md           # This file
├── requirements.txt    # Python dependencies
├── .env.example        # Environment template
├── .gitignore         # Git ignore rules
├── approve.py         # USDC allowance approval (run once)
├── scanner.py         # Find active markets
└── sniper.py          # Main trading bot
```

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
