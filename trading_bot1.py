import os
import logging
import time
from binance.client import Client
from binance.enums import *
from binance.exceptions import BinanceAPIException
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# --- 1. Logging Setup ---
# Logs to both file and console
logging.basicConfig(
    filename='trading_bot.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
logging.getLogger('').addHandler(console)

class BasicBot:
    def __init__(self, api_key, api_secret):
        """
        Initializes the Binance Client for the Futures Testnet/Demo.
        """
        try:
            # Initialize client
            self.client = Client(api_key, api_secret, testnet=True)
            
            # --- FORCE DEMO URL ---
            # Explicitly set the URLs for the new Binance Demo environment
            self.client.FUTURES_TESTNET_URL = 'https://demo-fapi.binance.com/fapi'
            self.client.API_URL = 'https://demo-api.binance.com/api'
            
            # Verify connection
            self.client.futures_ping()
            logging.info("Successfully connected to Binance Demo Trading.")
            
        except BinanceAPIException as e:
            logging.error(f"Failed to connect: {e}")
            raise e

    def get_balance(self, asset='USDT'):
        """Check USDT balance"""
        try:
            balances = self.client.futures_account_balance()
            for balance in balances:
                if balance['asset'] == asset:
                    return float(balance['balance'])
            return 0.0
        except BinanceAPIException as e:
            logging.error(f"Error fetching balance: {e}")
            return None

    def place_market_order(self, symbol, side, quantity):
        """
        Places a Market Order (executes immediately).
        """
        try:
            logging.info(f"Placing {side} MARKET order for {quantity} {symbol}...")
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type=ORDER_TYPE_MARKET,
                quantity=quantity
            )
            
            logging.info(f"Order Executed! ID: {order['orderId']}, Status: {order['status']}")
            return order
        except BinanceAPIException as e:
            logging.error(f"Market Order Failed: {e}")
            return None

    def place_limit_order(self, symbol, side, quantity, price):
        """
        Places a Limit Order (executes only at specific price).
        """
        try:
            logging.info(f"Placing {side} LIMIT order for {quantity} {symbol} at {price}...")
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type=ORDER_TYPE_LIMIT,
                timeInForce=TIME_IN_FORCE_GTC, # Good Till Cancelled
                quantity=quantity,
                price=price
            )
            
            logging.info(f"Limit Order Placed! ID: {order['orderId']}, Status: {order['status']}")
            return order
        except BinanceAPIException as e:
            logging.error(f"Limit Order Failed: {e}")
            return None

    def place_stop_market_order(self, symbol, side, quantity, stop_price):
        """
        Places a Stop-Market Order (executes market order when price hits trigger).
        Useful for Stop-Loss protection.
        """
        try:
            logging.info(f"Placing {side} STOP_MARKET order for {quantity} {symbol} at trigger {stop_price}...")
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type=ORDER_TYPE_STOP_MARKET,
                stopPrice=stop_price,     # The trigger price
                quantity=quantity
            )
            
            logging.info(f"Stop Order Placed! ID: {order['orderId']}, Status: {order['status']}")
            return order
        except BinanceAPIException as e:
            logging.error(f"Stop Order Failed: {e}")
            return None

# --- Main CLI Interface ---
def main():
    api_key = os.getenv("BINANCE_TESTNET_API_KEY")
    api_secret = os.getenv("BINANCE_TESTNET_SECRET_KEY")

    if not api_key or not api_secret:
        print("Error: Keys missing from .env file.")
        return

    try:
        bot = BasicBot(api_key, api_secret)
        print(f"\n--- 🤖 Binance Trading Bot (Demo/Testnet) ---")
        print(f"Balance: {bot.get_balance()} USDT")
        
        symbol = "BTCUSDT"  # Hardcoded for safety in this demo
        
        while True:
            print(f"\nCurrent Symbol: {symbol}")
            print("Select Action:")
            print("1. Buy Market (Long)")
            print("2. Sell Market (Short)")
            print("3. Buy Limit")
            print("4. Sell Limit")
            print("5. Stop-Loss (Stop Market)")
            print("6. Exit")
            
            choice = input("Enter choice (1-6): ")
            
            if choice == '6':
                print("Exiting...")
                break
                
            # --- MARKET ORDERS ---
            if choice in ['1', '2']:
                qty = float(input("Enter Quantity (e.g., 0.005): "))
                side = SIDE_BUY if choice == '1' else SIDE_SELL
                bot.place_market_order(symbol, side, qty)
            
            # --- LIMIT ORDERS ---
            elif choice in ['3', '4']:
                qty = float(input("Enter Quantity (e.g., 0.005): "))
                price = float(input("Enter Limit Price (e.g., 90000): "))
                side = SIDE_BUY if choice == '3' else SIDE_SELL
                bot.place_limit_order(symbol, side, qty, price)
            
            # --- STOP ORDERS ---
            elif choice == '5':
                qty = float(input("Enter Quantity (e.g., 0.005): "))
                stop_price = float(input("Enter Stop Trigger Price: "))
                
                # Logic check: Stop Loss for Long is Sell; Stop Loss for Short is Buy
                direction = input("Is this Stop Loss for a Long (L) or Short (S) position? ").upper()
                side = SIDE_SELL if direction == 'L' else SIDE_BUY
                
                bot.place_stop_market_order(symbol, side, qty, stop_price)
                
            else:
                print("Invalid choice.")
                
            time.sleep(1) # Keeps the loop clean

    except Exception as e:
        print(f"Bot Critical Error: {e}")

if __name__ == "__main__":
    main()