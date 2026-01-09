#!/usr/bin/env python3
"""
Polymarket Vollautomatischer Sniper Bot
Scannt automatisch nach aktiven Markets und führt Trades automatisch aus.

⚡ VOLLAUTOMATISCH - Nur einmal starten, macht alles selbst!
"""

import os
import asyncio
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
import pytz
import aiohttp
import websockets
from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON
from py_clob_client.order_builder.constants import BUY

# ============================================================================
# KONFIGURATION
# ============================================================================

# Trading Einstellungen (aus .env oder Standard)
TARGET_PRICE = 0.99      # Maximaler Kaufpreis
SNIPE_WINDOW = 1         # Sekunden vor Ende zum Ausführen
SCAN_INTERVAL = 60       # Sekunden zwischen Market-Scans

# Polymarket API Endpoints
GAMMA_API_URL = "https://gamma-api.polymarket.com/markets"
GAMMA_SEARCH_URL = "https://gamma-api.polymarket.com/public-search"
WS_URL = "wss://ws-subscriptions-clob.polymarket.com/ws/market"

# Timezone
ET = pytz.timezone('America/New_York')

# ============================================================================


class AutoSniper:
    """Vollautomatischer Market Scanner und Sniper"""

    def __init__(self, dry_run=True, trade_size=1, target_price=0.99):
        self.dry_run = dry_run
        self.trade_size = trade_size
        self.target_price = target_price

        # Client
        self.client = None

        # Tracking
        self.active_snipers = {}  # condition_id -> sniper task
        self.processed_markets = set()  # Already processed condition IDs

    def initialize_client(self):
        """Initialize Polymarket client"""
        load_dotenv()

        private_key = os.getenv('PRIVATE_KEY')
        chain_id = int(os.getenv('POLYGON_CHAIN_ID', '137'))

        if not private_key:
            raise ValueError("❌ PRIVATE_KEY nicht in .env gefunden")

        if not self.dry_run:
            self.client = ClobClient(
                key=private_key,
                chain_id=chain_id,
                host=POLYGON
            )
            print(f"✅ Polymarket Client initialisiert")
        else:
            print(f"ℹ️  DRY RUN Modus - Keine echten Trades")

    def get_current_15min_window(self):
        """Berechne aktuelles 15-Minuten Fenster"""
        now = datetime.now(ET)
        minute = (now.minute // 15) * 15
        window_start = now.replace(minute=minute, second=0, microsecond=0)
        window_end = window_start + timedelta(minutes=15)
        return window_start, window_end

    async def search_markets(self, session, query):
        """Suche Markets über Gamma API"""
        try:
            async with session.get(GAMMA_SEARCH_URL, params={'query': query}) as response:
                if response.status == 200:
                    return await response.json()
                return []
        except Exception as e:
            print(f"⚠️  Suchfehler: {e}")
            return []

    async def get_market_details(self, session, condition_id):
        """Hole detaillierte Market Informationen"""
        try:
            url = f"{GAMMA_API_URL}/{condition_id}"
            async with session.get(url) as response:
                if response.status == 200:
                    return await response.json()
                return None
        except Exception as e:
            return None

    def parse_market_end_time(self, market):
        """Extrahiere End-Zeit aus Market Daten"""
        try:
            end_time_str = (
                market.get('end_date_iso') or
                market.get('endDate') or
                market.get('end_time') or
                market.get('closingTime')
            )

            if end_time_str:
                end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
                return end_time.astimezone(ET)
            return None
        except:
            return None

    def is_market_eligible(self, end_time, max_minutes=20):
        """Prüfe ob Market für Sniping geeignet ist"""
        if not end_time:
            return False

        now = datetime.now(ET)
        time_until_end = (end_time - now).total_seconds() / 60

        # Market muss in den nächsten 20 Minuten enden
        return 0 < time_until_end <= max_minutes

    async def scan_for_markets(self):
        """Scanne nach aktiven 15-Minuten Markets"""
        start, end = self.get_current_15min_window()
        window_str = start.strftime('%H:%M')

        # Verschiedene Suchbegriffe
        search_queries = [
            f"Bitcoin {window_str}",
            f"Bitcoin Up or Down {window_str}",
            f"BTC {window_str}",
            f"Ethereum {window_str}",
            f"ETH {window_str}",
        ]

        found_markets = []

        async with aiohttp.ClientSession() as session:
            for query in search_queries:
                results = await self.search_markets(session, query)

                for market in results:
                    condition_id = market.get('condition_id') or market.get('conditionId')

                    if not condition_id or condition_id in self.processed_markets:
                        continue

                    # Hole Details
                    details = await self.get_market_details(session, condition_id)
                    if not details:
                        continue

                    # Prüfe End-Zeit
                    end_time = self.parse_market_end_time(details)
                    if not self.is_market_eligible(end_time):
                        continue

                    # Extrahiere Token IDs
                    tokens = details.get('tokens', [])
                    if len(tokens) < 2:
                        continue

                    yes_token = next((t for t in tokens if 'yes' in str(t.get('outcome', '')).lower()), tokens[0])
                    no_token = next((t for t in tokens if 'no' in str(t.get('outcome', '')).lower()), tokens[1])

                    yes_id = yes_token.get('token_id') or yes_token.get('tokenId')
                    no_id = no_token.get('token_id') or no_token.get('tokenId')

                    if not yes_id or not no_id:
                        continue

                    market_info = {
                        'condition_id': condition_id,
                        'question': details.get('question', 'N/A'),
                        'end_time': end_time,
                        'yes_token': yes_id,
                        'no_token': no_id
                    }

                    found_markets.append(market_info)

                await asyncio.sleep(0.5)  # Rate limiting

        return found_markets

    async def snipe_market(self, market):
        """Snipe einen einzelnen Market"""
        condition_id = market['condition_id']
        question = market['question']
        end_time = market['end_time']
        yes_token = market['yes_token']
        no_token = market['no_token']

        print(f"\n{'='*70}")
        print(f"🎯 SNIPER GESTARTET")
        print(f"{'='*70}")
        print(f"📊 Market: {question[:60]}")
        print(f"⏰ Endet: {end_time.strftime('%H:%M:%S')} ET")
        print(f"💰 Modus: {'DRY RUN' if self.dry_run else '🔴 LIVE'}")
        print(f"{'='*70}\n")

        # Market State
        best_yes_ask = None
        best_no_ask = None
        order_executed = False

        try:
            async with websockets.connect(WS_URL) as ws:
                # Subscribe
                subscribe_msg = {
                    "type": "subscribe",
                    "channel": "market",
                    "market": condition_id
                }
                await ws.send(json.dumps(subscribe_msg))

                last_status = 0

                while not order_executed:
                    try:
                        # Empfange Orderbook Updates
                        message = await asyncio.wait_for(ws.recv(), timeout=0.1)
                        data = json.loads(message)

                        # Parse Orderbook
                        if 'market' in data:
                            market_data = data['market']

                            if yes_token in market_data:
                                yes_data = market_data[yes_token]
                                if 'asks' in yes_data and len(yes_data['asks']) > 0:
                                    best_yes_ask = float(yes_data['asks'][0]['price'])

                            if no_token in market_data:
                                no_data = market_data[no_token]
                                if 'asks' in no_data and len(no_data['asks']) > 0:
                                    best_no_ask = float(no_data['asks'][0]['price'])

                    except asyncio.TimeoutError:
                        pass

                    # Zeit berechnen
                    now = datetime.now(ET)
                    time_remaining = (end_time - now).total_seconds()

                    # Market abgelaufen?
                    if time_remaining <= 0:
                        print(f"⏰ Market abgelaufen")
                        break

                    # Status Update (jede Sekunde)
                    if asyncio.get_event_loop().time() - last_status >= 1.0:
                        if best_yes_ask and best_no_ask:
                            winning = 'YES' if best_yes_ask > 0.50 else 'NO'
                            print(f"⏳ {time_remaining:5.1f}s | YES: ${best_yes_ask:.4f} | NO: ${best_no_ask:.4f} | Win: {winning}")
                        last_status = asyncio.get_event_loop().time()

                    # ===== SNIPE LOGIK =====
                    if 0 < time_remaining <= SNIPE_WINDOW:

                        if not best_yes_ask or not best_no_ask:
                            await asyncio.sleep(0.05)
                            continue

                        # Bestimme Gewinner-Seite
                        if best_yes_ask > 0.50:
                            winning_side = 'YES'
                            winning_price = best_yes_ask
                            winning_token = yes_token
                        elif best_no_ask > 0.50:
                            winning_side = 'NO'
                            winning_price = best_no_ask
                            winning_token = no_token
                        else:
                            await asyncio.sleep(0.05)
                            continue

                        # Preis gut genug?
                        if winning_price < self.target_price:
                            print(f"\n🎯 SNIPE CHANCE!")
                            print(f"   Seite: {winning_side}")
                            print(f"   Preis: ${winning_price:.4f}")
                            print(f"   Zeit: {time_remaining:.2f}s")

                            # Trade ausführen
                            success = await self.execute_trade(
                                winning_side,
                                winning_token,
                                winning_price,
                                question
                            )

                            if success:
                                order_executed = True
                                print(f"✅ Trade ausgeführt!\n")
                            else:
                                print(f"❌ Trade fehlgeschlagen\n")

                    await asyncio.sleep(0.05)

        except Exception as e:
            print(f"❌ Sniper Fehler: {e}")

        finally:
            # Market als verarbeitet markieren
            self.processed_markets.add(condition_id)
            if condition_id in self.active_snipers:
                del self.active_snipers[condition_id]

    async def execute_trade(self, side, token_id, price, question):
        """Führe Trade aus (oder simuliere)"""

        if self.dry_run:
            print(f"\n{'='*70}")
            print(f"💰 DRY RUN - WÜRDE KAUFEN:")
            print(f"{'='*70}")
            print(f"   Market: {question[:50]}")
            print(f"   Seite: {side}")
            print(f"   Preis: ${price:.4f}")
            print(f"   Menge: {self.trade_size} Shares")
            print(f"   Kosten: ${price * self.trade_size:.2f}")
            print(f"   Erwarteter Gewinn: ${(1.0 - price) * self.trade_size:.2f}")
            print(f"{'='*70}\n")
            return True

        try:
            print(f"\n{'='*70}")
            print(f"🚀 LIVE TRADE - AUSFÜHRUNG")
            print(f"{'='*70}")

            order = self.client.create_market_order(
                token_id=token_id,
                side=BUY,
                amount=self.trade_size,
                price=price,
                time_in_force='FOK'
            )

            print(f"✅ Order platziert!")
            print(f"   Order ID: {order.get('orderID', 'N/A')}")
            print(f"   Seite: {side}")
            print(f"   Preis: ${price:.4f}")
            print(f"{'='*70}\n")

            return True

        except Exception as e:
            print(f"\n❌ Trade fehlgeschlagen: {e}\n")
            return False

    async def main_loop(self):
        """Haupt-Loop: Scannt kontinuierlich und startet Sniper"""

        print(f"\n{'='*70}")
        print(f"🤖 VOLLAUTOMATISCHER POLYMARKET SNIPER")
        print(f"{'='*70}")
        print(f"💰 Modus: {'DRY RUN (Keine echten Trades)' if self.dry_run else '🔴 LIVE TRADING'}")
        print(f"📊 Zielpreis: ${self.target_price:.2f}")
        print(f"📦 Trade Größe: {self.trade_size} Shares")
        print(f"🔍 Scan Intervall: {SCAN_INTERVAL}s")
        print(f"⚡ Snipe Fenster: {SNIPE_WINDOW}s vor Ende")
        print(f"{'='*70}\n")

        # Initialize client
        self.initialize_client()

        scan_count = 0

        while True:
            try:
                scan_count += 1
                now = datetime.now(ET)

                print(f"\n🔍 Scan #{scan_count} - {now.strftime('%H:%M:%S')} ET")
                print(f"   Aktive Sniper: {len(self.active_snipers)}")

                # Scanne nach Markets
                markets = await self.scan_for_markets()

                if markets:
                    print(f"   ✅ {len(markets)} neue Market(s) gefunden")

                    for market in markets:
                        condition_id = market['condition_id']

                        # Verhindere Duplikate
                        if condition_id not in self.active_snipers:
                            # Starte Sniper als eigene Task
                            task = asyncio.create_task(self.snipe_market(market))
                            self.active_snipers[condition_id] = task

                            print(f"   🎯 Sniper gestartet für: {market['question'][:50]}")
                else:
                    print(f"   ⏳ Keine neuen Markets gefunden")

                # Warte bis nächster Scan
                print(f"   💤 Nächster Scan in {SCAN_INTERVAL}s...")
                await asyncio.sleep(SCAN_INTERVAL)

            except KeyboardInterrupt:
                print(f"\n\n⚠️  Bot gestoppt durch Benutzer")
                break

            except Exception as e:
                print(f"\n❌ Fehler im Main Loop: {e}")
                print(f"   Wiederhole in 10 Sekunden...")
                await asyncio.sleep(10)

        # Cleanup
        print(f"\n{'='*70}")
        print(f"🛑 Bot wird beendet...")
        print(f"   Warte auf {len(self.active_snipers)} aktive Sniper...")

        # Warte auf alle aktiven Sniper
        if self.active_snipers:
            await asyncio.gather(*self.active_snipers.values(), return_exceptions=True)

        print(f"✅ Alle Sniper beendet")
        print(f"{'='*70}\n")


async def main():
    """Hauptfunktion"""

    # Lade Konfiguration
    load_dotenv()

    dry_run = os.getenv('DRY_RUN', 'True').lower() == 'true'
    trade_size = int(os.getenv('TRADE_SIZE', '1'))

    # Erstelle und starte Bot
    bot = AutoSniper(
        dry_run=dry_run,
        trade_size=trade_size,
        target_price=TARGET_PRICE
    )

    await bot.main_loop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Bot beendet")
