#!/usr/bin/env python3
"""
Polymarket 15-Minute Market Scanner
Finds currently active 15-minute Bitcoin/Ethereum markets that are about to expire.
"""

import asyncio
import aiohttp
from datetime import datetime, timedelta
import pytz

# Polymarket Gamma API endpoint
GAMMA_API_URL = "https://gamma-api.polymarket.com/markets"
GAMMA_SEARCH_URL = "https://gamma-api.polymarket.com/public-search"

# Eastern Time timezone
ET = pytz.timezone('America/New_York')

def get_current_15min_window():
    """Calculate the current 15-minute time window in ET"""
    now = datetime.now(ET)

    # Round down to the nearest 15-minute mark
    minute = (now.minute // 15) * 15
    window_start = now.replace(minute=minute, second=0, microsecond=0)
    window_end = window_start + timedelta(minutes=15)

    return window_start, window_end

def format_time_window(start, end):
    """Format time window for display and search"""
    return {
        'display': f"{start.strftime('%H:%M')}–{end.strftime('%H:%M')} ET",
        'start_str': start.strftime('%H:%M'),
        'end_str': end.strftime('%H:%M'),
        'start': start,
        'end': end
    }

async def search_markets(session, query):
    """Search for markets using the Gamma API"""
    try:
        async with session.get(GAMMA_SEARCH_URL, params={'query': query}) as response:
            if response.status == 200:
                return await response.json()
            else:
                print(f"❌ API Error: Status {response.status}")
                return []
    except Exception as e:
        print(f"❌ Search Error: {e}")
        return []

async def get_market_details(session, condition_id):
    """Get detailed market information"""
    try:
        url = f"{GAMMA_API_URL}/{condition_id}"
        async with session.get(url) as response:
            if response.status == 200:
                return await response.json()
            return None
    except Exception as e:
        print(f"❌ Error fetching market details: {e}")
        return None

def parse_market_end_time(market):
    """Extract end time from market data"""
    try:
        # Try different possible field names
        end_time_str = (
            market.get('end_date_iso') or
            market.get('endDate') or
            market.get('end_time') or
            market.get('closingTime')
        )

        if end_time_str:
            # Parse ISO format timestamp
            end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
            return end_time.astimezone(ET)
        return None
    except Exception as e:
        print(f"⚠️  Could not parse end time: {e}")
        return None

def is_market_active_soon(end_time, max_minutes=20):
    """Check if market ends within the specified time window"""
    if not end_time:
        return False

    now = datetime.now(ET)
    time_until_end = (end_time - now).total_seconds() / 60

    return 0 < time_until_end <= max_minutes

async def find_active_15min_markets():
    """Find active 15-minute Bitcoin/Ethereum markets"""

    print("🔍 Scanning for active 15-minute markets...\n")

    # Get current 15-minute window
    start, end = get_current_15min_window()
    window = format_time_window(start, end)

    print(f"📅 Current Time: {datetime.now(ET).strftime('%H:%M:%S')} ET")
    print(f"⏰ Current 15-Min Window: {window['display']}\n")

    # Search queries for different market types
    search_queries = [
        f"Bitcoin {window['start_str']}",
        f"Bitcoin Up or Down {window['start_str']}",
        f"BTC {window['start_str']}",
        f"Ethereum {window['start_str']}",
        f"ETH {window['start_str']}",
    ]

    active_markets = []

    async with aiohttp.ClientSession() as session:
        for query in search_queries:
            print(f"🔎 Searching: '{query}'")
            results = await search_markets(session, query)

            if not results:
                continue

            # Process each result
            for market in results:
                condition_id = market.get('condition_id') or market.get('conditionId')

                if not condition_id:
                    continue

                # Get detailed market info
                details = await get_market_details(session, condition_id)

                if not details:
                    continue

                # Parse end time
                end_time = parse_market_end_time(details)

                # Check if market is ending soon
                if is_market_active_soon(end_time, max_minutes=20):
                    market_info = {
                        'condition_id': condition_id,
                        'question': details.get('question', 'N/A'),
                        'end_time': end_time,
                        'tokens': details.get('tokens', []),
                        'market': details
                    }
                    active_markets.append(market_info)

            await asyncio.sleep(0.5)  # Rate limiting

    return active_markets

def display_market_info(market):
    """Display detailed market information"""
    print("\n" + "=" * 70)
    print("🎯 ACTIVE MARKET FOUND")
    print("=" * 70)

    print(f"\n📊 Question: {market['question']}")
    print(f"🆔 Condition ID: {market['condition_id']}")

    if market['end_time']:
        now = datetime.now(ET)
        minutes_left = (market['end_time'] - now).total_seconds() / 60
        print(f"⏰ Ends At: {market['end_time'].strftime('%H:%M:%S')} ET")
        print(f"⏳ Time Remaining: {minutes_left:.1f} minutes")

    print(f"\n💎 Tokens:")
    for token in market['tokens']:
        token_id = token.get('token_id') or token.get('tokenId')
        outcome = token.get('outcome', 'Unknown')
        print(f"   • {outcome}: {token_id}")

    print("\n" + "=" * 70)

    # Output format for easy copy-paste into sniper.py
    print("\n📋 COPY THIS TO sniper.py:")
    print("-" * 70)
    print(f"CONDITION_ID = '{market['condition_id']}'")

    tokens = market['tokens']
    if len(tokens) >= 2:
        yes_token = next((t for t in tokens if 'yes' in str(t.get('outcome', '')).lower()), tokens[0])
        no_token = next((t for t in tokens if 'no' in str(t.get('outcome', '')).lower()), tokens[1])

        yes_id = yes_token.get('token_id') or yes_token.get('tokenId')
        no_id = no_token.get('token_id') or no_token.get('tokenId')

        print(f"YES_TOKEN_ID = '{yes_id}'")
        print(f"NO_TOKEN_ID = '{no_id}'")

    if market['end_time']:
        print(f"END_TIME = '{market['end_time'].isoformat()}'")

    print("-" * 70)

async def main():
    """Main execution function"""
    print("=" * 70)
    print("🚀 POLYMARKET 15-MINUTE MARKET SCANNER")
    print("=" * 70)
    print()

    markets = await find_active_15min_markets()

    if not markets:
        print("\n❌ No active 15-minute markets found")
        print("\n💡 Tips:")
        print("   • These markets run every 15 minutes during trading hours")
        print("   • Try running this script closer to :00, :15, :30, or :45")
        print("   • Make sure you're running during active market hours")
    else:
        print(f"\n✅ Found {len(markets)} active market(s)")

        for market in markets:
            display_market_info(market)

    print("\n" + "=" * 70)

if __name__ == "__main__":
    asyncio.run(main())
