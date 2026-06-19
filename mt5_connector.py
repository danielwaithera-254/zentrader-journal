# mt5_connector.py
import MetaTrader5 as mt5
from datetime import datetime, timedelta
import pandas as pd

class MT5Connector:
    def __init__(self, login: int, password: str, server: str):
        self.login = login
        self.password = password
        self.server = server
        self.connected = False

    def connect(self) -> bool:
        if not mt5.initialize():
            print(f"MT5 init failed, error: {mt5.last_error()}")
            return False
        authorized = mt5.login(self.login, password=self.password, server=self.server)
        if authorized:
            self.connected = True
            print(f"Connected to account {self.login} on {self.server}")
            return True
        else:
            print(f"Login failed, error: {mt5.last_error()}")
            mt5.shutdown()
            return False

    def get_closed_trades(self, days_back: int = 365) -> pd.DataFrame:
        if not self.connected:
            print("Not connected. Call connect() first.")
            return pd.DataFrame()

        to_date = datetime.now() + timedelta(days=1)
        from_date = to_date - timedelta(days=days_back)

        deals = mt5.history_deals_get(from_date, to_date)
        if deals is None or len(deals) == 0:
            print(f"No deals found in last {days_back} days. Error: {mt5.last_error()}")
            return pd.DataFrame()

        deals_df = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys())
        
        # Filter only exit deals (entry == 1, meaning closing trade)
        if 'entry' in deals_df.columns:
            trades_df = deals_df[deals_df['entry'] == 1].copy()
        else:
            trades_df = deals_df.copy()

        cols = ['time', 'symbol', 'type', 'volume', 'price', 'profit', 'commission', 'comment']
        available = [c for c in cols if c in trades_df.columns]
        trades_df = trades_df[available]

        trades_df['time'] = pd.to_datetime(trades_df['time'], unit='s')
        return trades_df

    def get_closed_trades_since(self, since_timestamp) -> pd.DataFrame:
        if not self.connected:
            print("Not connected. Call connect() first.")
            return pd.DataFrame()

        to_date = datetime.now() + timedelta(days=1)
        from_date = datetime.fromtimestamp(since_timestamp) - timedelta(days=1)

        deals = mt5.history_deals_get(from_date, to_date)
        if deals is None or len(deals) == 0:
            return pd.DataFrame()

        deals_df = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys())

        if 'entry' in deals_df.columns:
            trades_df = deals_df[deals_df['entry'] == 1].copy()
        else:
            trades_df = deals_df.copy()

        cols = ['time', 'symbol', 'type', 'volume', 'price', 'profit', 'commission', 'comment']
        available = [c for c in cols if c in trades_df.columns]
        trades_df = trades_df[available]

        trades_df['time'] = pd.to_datetime(trades_df['time'], unit='s')
        trades_df = trades_df[trades_df['time'] > pd.to_datetime(since_timestamp, unit='s')]
        return trades_df

    def disconnect(self):
        mt5.shutdown()
        self.connected = False
        print("Disconnected from MT5")

