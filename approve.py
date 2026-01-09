#!/usr/bin/env python3
"""
Polymarket USDC Allowance Approval Script
This script authorizes the Polymarket exchange to spend your USDC tokens.
You only need to run this once (unless you want to change the allowance).
"""

import os
from dotenv import load_dotenv
from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON

def approve_allowance():
    """Approve USDC spending allowance for Polymarket"""

    # Load environment variables
    load_dotenv()

    # Get configuration from .env
    private_key = os.getenv('PRIVATE_KEY')
    chain_id = int(os.getenv('POLYGON_CHAIN_ID', '137'))

    # Validate required environment variables
    if not private_key:
        print("❌ ERROR: PRIVATE_KEY not found in .env file")
        print("Please create a .env file with your credentials (see .env.example)")
        return False

    if not private_key.startswith('0x'):
        print("❌ ERROR: PRIVATE_KEY must start with '0x'")
        return False

    try:
        print("🔑 Initializing Polymarket client...")
        print(f"   Chain ID: {chain_id}")

        # Initialize the CLOB client
        client = ClobClient(
            key=private_key,
            chain_id=chain_id,
            host=POLYGON
        )

        print("✅ Client initialized successfully")
        print("\n💰 Setting USDC allowance...")
        print("   This authorizes the Polymarket exchange to spend your USDC")
        print("   (Required for trading)")

        # Set allowance for USDC spending
        # This allows the exchange to transfer USDC from your wallet when you place orders
        tx_hash = client.set_allowance()

        print(f"\n✅ SUCCESS!")
        print(f"   Transaction Hash: {tx_hash}")
        print(f"\n🎯 Your wallet is now approved to trade on Polymarket")
        print(f"   You can now run scanner.py and sniper.py")

        return True

    except ValueError as e:
        print(f"\n❌ Configuration Error: {e}")
        print("   Please check your .env file settings")
        return False

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        print(f"   Error type: {type(e).__name__}")
        print("\n🔍 Troubleshooting:")
        print("   1. Make sure your PRIVATE_KEY is correct")
        print("   2. Ensure you have USDC in your wallet")
        print("   3. Check you have enough MATIC for gas fees")
        print("   4. Verify your internet connection")
        return False

if __name__ == "__main__":
    print("=" * 70)
    print("🚀 POLYMARKET USDC ALLOWANCE APPROVAL")
    print("=" * 70)
    print()

    success = approve_allowance()

    print("\n" + "=" * 70)
    if success:
        print("✅ Approval complete!")
    else:
        print("❌ Approval failed - please fix the errors above")
    print("=" * 70)
