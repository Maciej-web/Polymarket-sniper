#!/usr/bin/env python3
"""
Polymarket Last-Second Sniper Bot
High-frequency trading bot that executes trades in the final second before market expiration.

STRATEGY: Buy assets guaranteed to settle at $1.00 that are trading below $0.99
in the last second due to panic or liquidity gaps.

⚠️  WARNING: This bot trades real money. Always test in DRY_RUN mode first!
"""

import os
import asyncio
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
import pytz
import websockets
from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON
from py_clob_client.order_builder.constants import BUY

# ============================================================================
# CONFIGURATION - UPDATE THESE VALUES FROM scanner.py OUTPUT
# ============================================================================

# Market Configuration (Get these from running scanner.py)
CONDITION_ID = ''  # Example: '0x1234...'
YES_TOKEN_ID = ''  # Token ID for YES outcome
NO_TOKEN_ID = ''   # Token ID for NO outcome
END_TIME = ''      # ISO format: '2024-01-15T10:15:00-05:00'

# Trading Configuration (Load from .env or use defaults)
DRY_RUN = True     # Set to False to enable real trading
TRADE_SIZE = 1     # Number of shares to buy (start with 1 for testing)
TARGET_PRICE = 0.99  # Maximum price willing to pay
SNIPE_WINDOW = 1   # Execute trade when this many seconds remain

# ============================================================================

# Eastern Time timezone
ET = pytz.timezone('America/New_York')

# WebSocket endpoint for Polymarket order book
WS_URL = "wss://ws-subscriptions-clob.polymarket.com/ws/market"


class MarketSniper:
    """Last-second market sniper bot"""

    def __init__(self, condition_id, yes_token, no_token, end_time,
                 dry_run=True, trade_size=1, target_price=0.99):

        self.condition_id = condition_id
        self.yes_token = yes_token
        self.no_token = no_token
        self.end_time = end_time
        self.dry_run = dry_run
        self.trade_size = trade_size
        self.target_price = target_price

        # Market state
        self.best_yes_ask = None
        self.best_no_ask = None
        self.order_executed = False
        self.winning_side = None

        # Client (initialized later)
        self.client = None

    def initialize_client(self):
        """Initialize the Polymarket CLOB client"""
        load_dotenv()

        private_key = os.getenv('PRIVATE_KEY')
        chain_id = int(os.getenv('POLYGON_CHAIN_ID', '137'))

        if not private_key:
            raise ValueError("PRIVATE_KEY not found in .env file")

        self.client = ClobClient(
            key=private_key,
            chain_id=chain_id,
            host=POLYGON
        )

        print(f"✅ Client initialized")

    def get_time_remaining(self):
        """Calculate seconds remaining until market expiration"""
        now = datetime.now(self.end_time.tzinfo)
        delta = self.end_time - now
        return delta.total_seconds()

    def determine_winning_side(self):
        """Determine which side is likely to win based on price"""
        if self.best_yes_ask and self.best_no_ask:
            # The side trading above 0.50 is the likely winner
            if self.best_yes_ask > 0.50:
                return 'YES'
            elif self.best_no_ask > 0.50:
                return 'NO'
        return None

    async def process_orderbook_update(self, data):
        """Process incoming order book data from WebSocket"""
        try:
            # Extract best ask prices
            if 'market' in data:
                market_data = data['market']

                # YES side
                if self.yes_token in market_data:
                    yes_data = market_data[self.yes_token]
                    if 'asks' in yes_data and len(yes_data['asks']) > 0:
                        self.best_yes_ask = float(yes_data['asks'][0]['price'])

                # NO side
                if self.no_token in market_data:
                    no_data = market_data[self.no_token]
                    if 'asks' in no_data and len(no_data['asks']) > 0:
                        self.best_no_ask = float(no_data['asks'][0]['price'])

        except Exception as e:
            print(f"⚠️  Error processing orderbook: {e}")

    def format_time_remaining(self, seconds):
        """Format seconds into readable string"""
        if seconds < 0:
            return "EXPIRED"
        elif seconds < 60:
            return f"{seconds:.1f}s"
        else:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes}m {secs}s"

    async def execute_trade(self, side, price):
        """Execute a trade (or simulate in dry-run mode)"""

        token_id = self.yes_token if side == 'YES' else self.no_token

        if self.dry_run:
            print(f"\n{'='*70}")
            print(f"🎯 DRY RUN - WOULD EXECUTE TRADE")
            print(f"{'='*70}")
            print(f"   Side: {side}")
            print(f"   Token: {token_id}")
            print(f"   Price: ${price:.4f}")
            print(f"   Size: {self.trade_size} shares")
            print(f"   Total Cost: ${price * self.trade_size:.2f}")
            print(f"   Expected Profit: ${(1.0 - price) * self.trade_size:.2f}")
            print(f"{'='*70}\n")
            return True

        try:
            print(f"\n{'='*70}")
            print(f"🚀 EXECUTING LIVE TRADE")
            print(f"{'='*70}")

            # Create and post order
            # FOK = Fill or Kill (either fills completely or cancels)
            order = self.client.create_market_order(
                token_id=token_id,
                side=BUY,
                amount=self.trade_size,
                price=price,
                time_in_force='FOK'  # Fill or Kill
            )

            print(f"✅ Order submitted!")
            print(f"   Order ID: {order.get('orderID', 'N/A')}")
            print(f"   Side: {side}")
            print(f"   Price: ${price:.4f}")
            print(f"   Size: {self.trade_size}")
            print(f"{'='*70}\n")

            return True

        except Exception as e:
            print(f"\n❌ Trade execution failed: {e}\n")
            return False

    async def monitor_and_snipe(self):
        """Main monitoring loop with WebSocket connection"""

        print(f"\n{'='*70}")
        print(f"🎯 SNIPER ACTIVATED")
        print(f"{'='*70}")
        print(f"   Condition ID: {self.condition_id}")
        print(f"   Target Price: ${self.target_price:.2f}")
        print(f"   Trade Size: {self.trade_size} shares")
        print(f"   Snipe Window: {SNIPE_WINDOW}s")
        print(f"   Mode: {'DRY RUN' if self.dry_run else '🔴 LIVE TRADING'}")
        print(f"   End Time: {self.end_time.strftime('%H:%M:%S')} ET")
        print(f"{'='*70}\n")

        try:
            # Connect to WebSocket
            async with websockets.connect(WS_URL) as ws:
                print("📡 Connected to Polymarket WebSocket\n")

                # Subscribe to market updates
                subscribe_msg = {
                    "type": "subscribe",
                    "channel": "market",
                    "market": self.condition_id
                }
                await ws.send(json.dumps(subscribe_msg))
                print(f"✅ Subscribed to market updates\n")

                # Main monitoring loop
                last_update = 0

                while not self.order_executed:
                    try:
                        # Non-blocking receive with timeout
                        message = await asyncio.wait_for(ws.recv(), timeout=0.1)
                        data = json.loads(message)
                        await self.process_orderbook_update(data)

                    except asyncio.TimeoutError:
                        pass  # No message received, continue

                    # Get time remaining
                    time_remaining = self.get_time_remaining()

                    # Check if market has expired
                    if time_remaining <= 0:
                        print(f"\n⏰ Market has expired")
                        break

                    # Display status every second
                    now = asyncio.get_event_loop().time()
                    if now - last_update >= 1.0:
                        self.winning_side = self.determine_winning_side()

                        status = (
                            f"⏳ {self.format_time_remaining(time_remaining)} | "
                            f"YES: ${self.best_yes_ask:.4f} | "
                            f"NO: ${self.best_no_ask:.4f} | "
                            f"Winning: {self.winning_side or 'N/A'}"
                        )
                        print(status)

                        last_update = now

                    # ====== SNIPE LOGIC ======
                    # Execute when time remaining is <= SNIPE_WINDOW but > 0
                    if 0 < time_remaining <= SNIPE_WINDOW:

                        winning_side = self.determine_winning_side()

                        if not winning_side:
                            print(f"⚠️  Cannot determine winning side, skipping")
                            await asyncio.sleep(0.1)
                            continue

                        # Get the price of the winning side
                        winning_price = (
                            self.best_yes_ask if winning_side == 'YES'
                            else self.best_no_ask
                        )

                        # Check if price is favorable
                        if winning_price and winning_price < self.target_price:
                            print(f"\n🎯 SNIPE OPPORTUNITY DETECTED!")
                            print(f"   Winning Side: {winning_side}")
                            print(f"   Price: ${winning_price:.4f}")
                            print(f"   Time Remaining: {time_remaining:.2f}s")

                            # Execute the trade
                            success = await self.execute_trade(
                                winning_side,
                                winning_price
                            )

                            if success:
                                self.order_executed = True
                                print(f"✅ Trade executed successfully!\n")
                            else:
                                print(f"❌ Trade failed, will retry\n")

                        elif winning_price:
                            print(f"⚠️  Price too high: ${winning_price:.4f} > ${self.target_price:.2f}")

                    # Small delay to prevent CPU spinning
                    await asyncio.sleep(0.05)

        except websockets.exceptions.WebSocketException as e:
            print(f"\n❌ WebSocket error: {e}")
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")
            import traceback
            traceback.print_exc()

    async def run(self):
        """Main entry point"""
        try:
            # Initialize client
            if not self.dry_run:
                self.initialize_client()
            else:
                print("ℹ️  DRY RUN mode - client initialization skipped\n")

            # Start monitoring
            await self.monitor_and_snipe()

        except Exception as e:
            print(f"\n❌ Fatal error: {e}")
            import traceback
            traceback.print_exc()


def validate_configuration():
    """Validate that all required configuration is set"""
    errors = []

    if not CONDITION_ID:
        errors.append("CONDITION_ID is not set")

    if not YES_TOKEN_ID:
        errors.append("YES_TOKEN_ID is not set")

    if not NO_TOKEN_ID:
        errors.append("NO_TOKEN_ID is not set")

    if not END_TIME:
        errors.append("END_TIME is not set")

    return errors


async def main():
    """Main execution function"""
    print("=" * 70)
    print("🚀 POLYMARKET LAST-SECOND SNIPER BOT")
    print("=" * 70)
    print()

    # Load configuration from environment if available
    load_dotenv()
    dry_run = os.getenv('DRY_RUN', 'True').lower() == 'true'
    trade_size = int(os.getenv('TRADE_SIZE', TRADE_SIZE))

    # Validate configuration
    errors = validate_configuration()
    if errors:
        print("❌ Configuration errors:")
        for error in errors:
            print(f"   • {error}")
        print("\n💡 Run scanner.py to find active markets and get the required IDs")
        print("=" * 70)
        return

    # Parse end time
    try:
        end_time = datetime.fromisoformat(END_TIME)
        if end_time.tzinfo is None:
            end_time = ET.localize(end_time)
    except Exception as e:
        print(f"❌ Invalid END_TIME format: {e}")
        print("   Expected ISO format: '2024-01-15T10:15:00-05:00'")
        return

    # Check if we're too early or too late
    time_remaining = (end_time - datetime.now(ET)).total_seconds()

    if time_remaining < 0:
        print(f"❌ Market has already expired")
        print(f"   Ended at: {end_time.strftime('%H:%M:%S')} ET")
        return

    if time_remaining > 1800:  # 30 minutes
        print(f"⚠️  Warning: Market expires in {time_remaining/60:.1f} minutes")
        print(f"   Consider running this closer to expiration time")
        print()

    # Create and run sniper
    sniper = MarketSniper(
        condition_id=CONDITION_ID,
        yes_token=YES_TOKEN_ID,
        no_token=NO_TOKEN_ID,
        end_time=end_time,
        dry_run=dry_run,
        trade_size=trade_size,
        target_price=TARGET_PRICE
    )

    await sniper.run()

    print("\n" + "=" * 70)
    print("✅ Sniper session complete")
    print("=" * 70)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Bot stopped by user")
        print("=" * 70)
