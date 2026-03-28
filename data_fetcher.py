import yfinance as yf
import pandas as pd
import requests
from bs4 import BeautifulSoup
import datetime

class DataFetcher:
    def __init__(self):
        pass

    def get_nifty_500_data(self):
        """Fetches Nifty 500 data (Symbol, Company, Industry) from NSE website."""
        url = "https://archives.nseindia.com/content/indices/ind_nifty500list.csv"
        try:
            df = pd.read_csv(url)
            df['Symbol'] = df['Symbol'] + ".NS"
            return df
        except Exception as e:
            print(f"Error fetching Nifty 500: {e}")
            return pd.DataFrame()

    def get_nifty_50_tickers(self):
        """Returns a list of Nifty 50 symbols."""
        # Top 50 companies on NSE
        nifty50_symbols = [
            'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'ICICIBANK.NS', 'INFY.NS', 'BHARTIARTL.NS', 'SBI.NS', 'LICI.NS', 'ITC.NS', 'HINDUNILVR.NS',
            'LT.NS', 'BAJFINANCE.NS', 'HCLTECH.NS', 'MARUTI.NS', 'SUNPHARMA.NS', 'ADANIENT.NS', 'KOTAKBANK.NS', 'TITAN.NS', 'ONGC.NS', 'TATAMOTORS.NS',
            'NTPC.NS', 'AXISBANK.NS', 'ADANIPORTS.NS', 'ULTRACEMCO.NS', 'ASIANPAINT.NS', 'COALINDIA.NS', 'BAJAJFINSV.NS', 'TATASTEEL.NS', 'M&M.NS', 'JSWSTEEL.NS',
            'POWERGRID.NS', 'NESTLEIND.NS', 'GRASIM.NS', 'APOLLOHOSP.NS', 'TECHM.NS', 'WIPRO.NS', 'HINDALCO.NS', 'SBILIFE.NS', 'INDUSINDBK.NS', 'DRREDDY.NS',
            'BAJAJ-AUTO.NS', 'CIPLA.NS', 'EICHERMOT.NS', 'BPCL.NS', 'DIVISLAB.NS', 'HEROMOTOCO.NS', 'BRITANNIA.NS', 'SHRIRAMFIN.NS', 'TATACONSUM.NS', 'BEL.NS'
        ]
        return [{"Symbol": sym, "Company Name": sym.split('.')[0], "Industry": "Nifty 50"} for sym in nifty50_symbols]

    def get_all_fo_tickers(self):
        """Returns a list of all stocks currently available in NSE F&O segment."""
        # This list is representative of the NSE F&O segment (~180 stocks)
        fo_symbols = [
            'AARTIIND.NS', 'ABB.NS', 'ABBOTINDIA.NS', 'ABCAPITAL.NS', 'ABFRL.NS', 'ACC.NS', 'ADANIENT.NS', 'ADANIPORTS.NS', 'ALKEM.NS', 'AMBUJACEM.NS',
            'APOLLOHOSP.NS', 'APOLLOTYRE.NS', 'ASHOKLEY.NS', 'ASIANPAINT.NS', 'ASTRAL.NS', 'ATUL.NS', 'AUBANK.NS', 'AUROPHARMA.NS', 'AXISBANK.NS', 'BAJAJ-AUTO.NS',
            'BAJAJFINSV.NS', 'BAJFINANCE.NS', 'BALKRISIND.NS', 'BALRAMCHIN.NS', 'BANDHANBNK.NS', 'BANKBARODA.NS', 'BATAINDIA.NS', 'BEL.NS', 'BERGEPAINT.NS', 'BHARATFORG.NS',
            'BHARTIARTL.NS', 'BHEL.NS', 'BIOCON.NS', 'BSOFT.NS', 'BPCL.NS', 'BRITANNIA.NS', 'CANBK.NS', 'CANFINHOME.NS', 'CHAMBLFERT.NS', 'CHOLAFIN.NS',
            'CIPLA.NS', 'COALINDIA.NS', 'COFORGE.NS', 'COLPAL.NS', 'CONCOR.NS', 'COROMANDEL.NS', 'CROMPTON.NS', 'CUB.NS', 'CUMMINSIND.NS', 'DABUR.NS',
            'DALBHARAT.NS', 'DEEPAKNTR.NS', 'DELHIVERY.NS', 'DIVISLAB.NS', 'DIXON.NS', 'DLF.NS', 'DRREDDY.NS', 'EICHERMOT.NS', 'ESCORTS.NS', 'EXIDEIND.NS',
            'FEDERALBNK.NS', 'GAIL.NS', 'GLENMARK.NS', 'GMRINFRA.NS', 'GNFC.NS', 'GODREJCP.NS', 'GODREJPROP.NS', 'GRASIM.NS', 'GUJGASLTD.NS', 'HAL.NS',
            'HAVELLS.NS', 'HCLTECH.NS', 'HDFCBANK.NS', 'HDFCLIFE.NS', 'HEROMOTOCO.NS', 'HINDALCO.NS', 'HINDCOPPER.NS', 'HINDPETRO.NS', 'HINDUNILVR.NS', 'ICICIBANK.NS',
            'ICICIGI.NS', 'ICICIPRULI.NS', 'IDFC.NS', 'IDFCFIRSTB.NS', 'IEX.NS', 'IGL.NS', 'INDHOTEL.NS', 'INDIACEM.NS', 'INDIAMART.NS', 'INDIGO.NS',
            'INDUSINDBK.NS', 'INDUSTOWER.NS', 'INFY.NS', 'IOC.NS', 'IRCTC.NS', 'ITC.NS', 'JINDALSTEL.NS', 'JKCEMENT.NS', 'JSWSTEEL.NS', 'JUBLFOOD.NS',
            'KOTAKBANK.NS', 'L&TFH.NS', 'LALPATHLAB.NS', 'LAURUSLABS.NS', 'LICHSGFIN.NS', 'LT.NS', 'LTIM.NS', 'LTTS.NS', 'LUPIN.NS', 'M&M.NS',
            'M&MFIN.NS', 'MANAPPURAM.NS', 'MARICO.NS', 'MARUTI.NS', 'MCDOWELL-N.NS', 'MCX.NS', 'METROPOLIS.NS', 'MFSL.NS', 'MGL.NS', 'MOTHERSON.NS',
            'MPHASIS.NS', 'MRF.NS', 'MUTHOOTFIN.NS', 'NATIONALUM.NS', 'NAVINFLUOR.NS', 'NESTLEIND.NS', 'NMDC.NS', 'NTPC.NS', 'OBEROIRLTY.NS', 'OFSS.NS',
            'ONGC.NS', 'PAGEIND.NS', 'PEL.NS', 'PERSISTENT.NS', 'PETRONET.NS', 'PFC.NS', 'PIDILITIND.NS', 'PIIND.NS', 'PNB.NS', 'POLYCAB.NS',
            'POWERGRID.NS', 'PVRINOX.NS', 'RAMCOCEM.NS', 'RBLBANK.NS', 'RECHAL.NS', 'RECLTD.NS', 'RELIANCE.NS', 'SAIL.NS', 'SBICARD.NS', 'SBILIFE.NS',
            'SBIN.NS', 'SHREECEM.NS', 'SHRIRAMFIN.NS', 'SIEMENS.NS', 'SRF.NS', 'SUNPHARMA.NS', 'SUNTV.NS', 'SYNGENE.NS', 'TATACOMM.NS', 'TATACONSUM.NS',
            'TATAMOTORS.NS', 'TATAPOWER.NS', 'TATASTEEL.NS', 'TCS.NS', 'TECHM.NS', 'TITAN.NS', 'TORNTPHARM.NS', 'TRENT.NS', 'TVSMOTOR.NS', 'UBL.NS',
            'ULTRACEMCO.NS', 'UPL.NS', 'VEDL.NS', 'VOLTAS.NS', 'WIPRO.NS', 'ZEEL.NS', 'ZYDUSLIFE.NS'
        ]
        return [{"Symbol": sym, "Company Name": sym.split('.')[0], "Industry": "F&O Segment"} for sym in fo_symbols]

    def get_fo_indices_tickers(self):
        """Returns a list of NSE Indices available for F&O trading."""
        indices = [
            {"Symbol": "^NSEI", "Company Name": "NIFTY 50", "Industry": "Index"},
            {"Symbol": "^NSEBANK", "Company Name": "NIFTY BANK", "Industry": "Index"},
            {"Symbol": "NIFTY_FIN_SERVICE.NS", "Company Name": "FINNIFTY", "Industry": "Index"},
            {"Symbol": "NIFTY_MID_SELECT.NS", "Company Name": "MIDCAP SELECT", "Industry": "Index"}
        ]
        return indices

    def get_crypto_tickers(self):
        """Returns a list of high-volume cryptocurrency pairs."""
        return [
            {"Symbol": "BTC-USD", "Company Name": "Bitcoin", "Industry": "Crypto"},
            {"Symbol": "ETH-USD", "Company Name": "Ethereum", "Industry": "Crypto"},
            {"Symbol": "SOL-USD", "Company Name": "Solana", "Industry": "Crypto"},
            {"Symbol": "BNB-USD", "Company Name": "Binance Coin", "Industry": "Crypto"},
            {"Symbol": "XRP-USD", "Company Name": "Ripple", "Industry": "Crypto"},
            {"Symbol": "ADA-USD", "Company Name": "Cardano", "Industry": "Crypto"},
            {"Symbol": "DOGE-USD", "Company Name": "Dogecoin", "Industry": "Crypto"}
        ]

    def get_global_tickers(self):
        """Returns a list of major US/Global tech and growth stocks."""
        return [
            {"Symbol": "AAPL", "Company Name": "Apple Inc.", "Industry": "Technology"},
            {"Symbol": "MSFT", "Company Name": "Microsoft", "Industry": "Technology"},
            {"Symbol": "GOOGL", "Company Name": "Alphabet (Google)", "Industry": "Technology"},
            {"Symbol": "AMZN", "Company Name": "Amazon", "Industry": "E-Commerce"},
            {"Symbol": "TSLA", "Company Name": "Tesla", "Industry": "Automotive"},
            {"Symbol": "NVDA", "Company Name": "NVIDIA", "Industry": "Semiconductors"},
            {"Symbol": "META", "Company Name": "Meta (Facebook)", "Industry": "Social Media"},
            {"Symbol": "NFLX", "Company Name": "Netflix", "Industry": "Entertainment"}
        ]

    def get_all_nse_data(self, nifty_data=None):
        """Fetches all NSE-listed equities (~2000+ stocks) and maps industries from nifty_data."""
        url = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"
        try:
            df = pd.read_csv(url)
            # Keep only EQ series (normal equity)
            df = df[df[' SERIES'].str.strip() == 'EQ'].copy()
            # Normalise column names
            df = df.rename(columns={
                'SYMBOL': 'Symbol',
                'NAME OF COMPANY': 'Company Name'
            })
            df['Symbol'] = df['Symbol'].str.strip() + ".NS"
            df['Company Name'] = df['Company Name'].str.strip()
            
            # Map industries from nifty_data if provided
            if nifty_data is not None and not nifty_data.empty:
                # Merge industry from nifty_data (Symbol vs Symbol)
                lookup = nifty_data[['Symbol', 'Industry']].drop_duplicates()
                df = df.merge(lookup, on='Symbol', how='left')
                df['Industry'] = df['Industry'].fillna('Unknown')
            else:
                df['Industry'] = 'Unknown'
                
            return df[['Symbol', 'Company Name', 'Industry']].reset_index(drop=True)
        except Exception as e:
            print(f"Error fetching all NSE data: {e}")
            return pd.DataFrame()

    def get_industry_list(self, df):
        """Returns unique industries from the Nifty 500 dataframe."""
        if df.empty:
            return []
        return sorted(df['Industry'].unique().tolist())

    def get_sectoral_indices_data(self):
        """Fetches latest data for major NSE sectoral indices."""
        sectors = {
            "Nifty Bank": "^NSEBANK",
            "Nifty IT": "^CNXIT",
            "Nifty Auto": "^CNXAUTO",
            "Nifty FMCG": "^CNXFMCG",
            "Nifty Pharma": "^CNXPHARMA",
            "Nifty Metal": "^CNXMETAL",
            "Nifty Reality": "^CNXREALTY",
            "Nifty Media": "^CNXMEDIA",
            "Nifty Energy": "^CNXENERGY",
            "Nifty Infra": "^CNXINFRA"
        }
        
        sector_data = []
        for name, ticker in sectors.items():
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period="6mo")
                if not hist.empty:
                    # Calculate momentum
                    price_now = hist['Close'].iloc[-1]
                    price_1m = hist['Close'].iloc[-22] if len(hist) > 22 else hist['Close'].iloc[0]
                    price_3m = hist['Close'].iloc[-66] if len(hist) > 66 else hist['Close'].iloc[0]
                    
                    m_1m = ((price_now / price_1m) - 1) * 100
                    m_3m = ((price_now / price_3m) - 1) * 100
                    
                    sector_data.append({
                        "Sector": name,
                        "Ticker": ticker,
                        "Price": round(price_now, 2),
                        "1M %": round(m_1m, 2),
                        "3M %": round(m_3m, 2),
                        "Trend": "Bullish" if m_1m > 0 and m_3m > 0 else ("Bearish" if m_1m < 0 and m_3m < 0 else "Neutral")
                    })
            except Exception as e:
                print(f"Error fetching {name}: {e}")
                
        return pd.DataFrame(sector_data)

    def get_bse_500_tickers(self):
        """Returns a sample list of top BSE tickers (since bsedata3 is unreliable)."""
        # In a production app, we would fetch this from the BSE website.
        # For now, we provide top companies with .BO suffix.
        return ["RELIANCE.BO", "TCS.BO", "INFY.BO", "HDFCBANK.BO", "ICICIBANK.BO", "WIT.BO"]

    def get_historical_data(self, ticker, period="max"):
        """Fetches historical OHLCV data for a given ticker."""
        try:
            stock = yf.Ticker(ticker)
            df = stock.history(period=period)
            return df
        except Exception as e:
            print(f"Error fetching data for {ticker}: {e}")
            return pd.DataFrame()

    def get_corporate_news(self, ticker):
        """Fetches recent news/events for a ticker via Google News scraping (Basic)."""
        search_query = f"{ticker} stock news"
        url = f"https://www.google.com/search?q={search_query}&tbm=nws"
        headers = {'User-Agent': 'Mozilla/5.0'}
        
        try:
            response = requests.get(url, headers=headers)
            soup = BeautifulSoup(response.text, 'html.parser')
            news_items = []
            for g in soup.find_all('div', class_='SoTq7e'): # Common class for news results
                title = g.find('div', class_='n0W69d').text if g.find('div', class_='n0W69d') else "No Title"
                snippet = g.find('div', class_='GI74S').text if g.find('div', class_='GI74S') else ""
                news_items.append({"title": title, "snippet": snippet})
            return news_items[:5]
        except Exception as e:
            print(f"Error fetching news for {ticker}: {e}")
            return []

    def get_fundamental_data(self, ticker):
        """Fetches comprehensive fundamental metrics using yfinance info."""
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            return {
                # Valuation
                "PE Ratio": info.get('trailingPE', info.get('forwardPE', 'N/A')),
                "Forward PE": info.get('forwardPE', 'N/A'),
                "Price to Book": info.get('priceToBook', 'N/A'),
                "EV to EBITDA": info.get('enterpriseToEbitda', 'N/A'),
                "Price to Sales": info.get('priceToSalesTrailing12Months', 'N/A'),
                "PEG Ratio": info.get('pegRatio', 'N/A'),
                
                # Margins & Profitability
                "Profit Margin": info.get('profitMargins', 'N/A'),
                "Operating Margin": info.get('operatingMargins', 'N/A'),
                "EBITDA Margin": info.get('ebitdaMargins', 'N/A'),
                "ROE": info.get('returnOnEquity', 'N/A'),
                "ROA": info.get('returnOnAssets', 'N/A'),
                
                # Growth & Earnings
                "EPS (Trailing)": info.get('trailingEps', 'N/A'),
                "EPS Growth (YoY)": info.get('earningsGrowth', 'N/A'),
                "Revenue Growth (YoY)": info.get('revenueGrowth', 'N/A'),
                "Target Price": info.get('targetMeanPrice', 'N/A'),
                
                # Financial Health
                "Debt to Equity": info.get('debtToEquity', 'N/A'),
                "Current Ratio": info.get('currentRatio', 'N/A'),
                "Quick Ratio": info.get('quickRatio', 'N/A'),
                "Free Cash Flow": info.get('freeCashflow', 'N/A'),
                
                # Market Data
                "Market Cap": info.get('marketCap', 'N/A'),
                "Beta": info.get('beta', 'N/A'),
                "Dividend Yield": info.get('dividendYield', 'N/A'),
                "Shares Outstanding": info.get('sharesOutstanding', 'N/A')
            }
        except Exception as e:
            print(f"Error fetching fundamental data for {ticker}: {e}")
            return {}

    def get_financial_statements(self, ticker):
        """Fetches Yearly and Quarterly financial statements."""
        try:
            stock = yf.Ticker(ticker)
            return {
                "Income Statement": {
                    "Yearly": stock.financials,
                    "Quarterly": stock.quarterly_financials
                },
                "Balance Sheet": {
                    "Yearly": stock.balance_sheet,
                    "Quarterly": stock.quarterly_balance_sheet
                },
                "Cash Flow": {
                    "Yearly": stock.cashflow,
                    "Quarterly": stock.quarterly_cashflow
                }
            }
        except Exception as e:
            print(f"Error fetching financial statements for {ticker}: {e}")
            return {}

if __name__ == "__main__":
    fetcher = DataFetcher()
    print("Fetching Nifty 500 Tickers...")
    nifty_tickers = fetcher.get_nifty_500_tickers()
    print(f"Found {len(nifty_tickers)} Nifty tickers.")
    
    if nifty_tickers:
        print(f"Fetching data for {nifty_tickers[0]}...")
        data = fetcher.get_historical_data(nifty_tickers[0], period="1y")
        print(data.head())
