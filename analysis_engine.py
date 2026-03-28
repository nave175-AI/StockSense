import pandas as pd
import numpy as np
import yfinance as yf

class AnalysisEngine:
    def __init__(self):
        pass

    def calculate_indicators(self, df, sma_windows=[22, 44, 20, 50]):
        """Calculates Technical Indicators (RSI, MACD, Multi-SMAs, Bollinger Bands, VWAP)."""
        if df.empty or len(df) < 26:
            return df

        # Dynamic Moving Averages (user-configurable)
        for window in sma_windows:
            df[f'SMA_{window}'] = df['Close'].rolling(window=window).mean()

        # Always compute the key strategic SMAs/EMAs for combo strategy
        df['SMA_50']  = df['Close'].rolling(window=50).mean()
        df['SMA_200'] = df['Close'].rolling(window=200).mean()
        df['EMA_200'] = df['Close'].ewm(span=200, adjust=False).mean()
        df['EMA_20']  = df['Close'].ewm(span=20, adjust=False).mean()

        # Relative Strength Index (RSI — 14 period)
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        # MACD (12/26/9)
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['Signal_Line'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Hist'] = df['MACD'] - df['Signal_Line']

        # Bollinger Bands (20-period SMA ± 2 standard deviations)
        df['BB_Middle'] = df['Close'].rolling(window=20).mean()
        bb_std = df['Close'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + (2 * bb_std)
        df['BB_Lower'] = df['BB_Middle'] - (2 * bb_std)
        df['BB_Width'] = ((df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle']) * 100  # Bandwidth %

        # VWAP (cumulative intraday; resets on each trading day boundary — daily approx using HLC/3)
        typical_price = (df['High'] + df['Low'] + df['Close']) / 3
        df['VWAP'] = (typical_price * df['Volume']).cumsum() / df['Volume'].cumsum()

        # Volume Indicators
        df['Vol_SMA_20'] = df['Volume'].rolling(window=20).mean()

        return df

    def generate_suggestions(self, df):
        """Generates investment suggestions based on technicals."""
        if df.empty or len(df) < 2:
            return "Insufficient Data"

        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        suggestions = []
        
        # Short Term (Technicals)
        if latest['RSI'] < 30:
            suggestions.append("SHORT TERM: Strong Buy (Oversold)")
        elif latest['RSI'] > 70:
            suggestions.append("SHORT TERM: Strong Sell (Overbought)")
        elif latest['MACD'] > latest['Signal_Line'] and prev['MACD'] <= prev['Signal_Line']:
            suggestions.append("SHORT TERM: Buy (MACD Crossover)")
        else:
            suggestions.append("SHORT TERM: Hold / Neutral")

        # Long Term (Trend)
        if latest['Close'] > latest['SMA_50']:
            suggestions.append("LONG TERM: Bullish (Above 50 SMA)")
        else:
            suggestions.append("LONG TERM: Bearish (Below 50 SMA)")
            
        return " | ".join(suggestions)

    def calculate_combo_score(self, df):
        """Evaluates the professional Combo Strategy and returns a score (0-4) with details."""
        if df.empty or len(df) < 100:
            return {"score": 0, "conditions": {}, "signal": "INSUFFICIENT DATA", "entry_reason": "", "exit_reason": ""}

        latest = df.iloc[-1]
        prev   = df.iloc[-2]

        conditions = {}

        # 1. TREND: Price above 200 EMA
        ema_200 = latest.get('EMA_200', np.nan)
        conditions['trend']  = bool(not np.isnan(ema_200) and latest['Close'] > ema_200)
        conditions['trend_detail'] = f"Price ₹{latest['Close']:.2f} {'>' if conditions['trend'] else '<'} EMA200 ₹{ema_200:.2f}"

        # 2. MOMENTUM: RSI between 40-55 and turning up (or crossing 30 upward)
        rsi = latest.get('RSI', np.nan)
        prev_rsi = prev.get('RSI', np.nan)
        rsi_turning_up = (not np.isnan(rsi)) and (not np.isnan(prev_rsi)) and (rsi > prev_rsi)
        rsi_in_zone    = (not np.isnan(rsi)) and (40 <= rsi <= 55)
        rsi_oversold_cross = (not np.isnan(rsi)) and (not np.isnan(prev_rsi)) and (rsi > 30 >= prev_rsi)
        conditions['rsi']    = bool(rsi_in_zone and rsi_turning_up) or bool(rsi_oversold_cross)
        conditions['rsi_detail'] = f"RSI {rsi:.1f} {'↑ in zone' if conditions['rsi'] else '(outside 40-55 zone)'}"

        # 3. MACD: Bullish crossover (MACD just crossed above Signal Line)
        macd      = latest.get('MACD', np.nan)
        sig       = latest.get('Signal_Line', np.nan)
        prev_macd = prev.get('MACD', np.nan)
        prev_sig  = prev.get('Signal_Line', np.nan)
        macd_cross = (not any(np.isnan([macd, sig, prev_macd, prev_sig])) and
                      macd > sig and prev_macd <= prev_sig)
        macd_bull  = (not any(np.isnan([macd, sig])) and macd > sig)  # Already above
        conditions['macd']   = bool(macd_cross)  # Strict: only on fresh crossover
        conditions['macd_detail'] = ("MACD Bullish Crossover ✅" if macd_cross
                                     else f"MACD {'Above' if macd_bull else 'Below'} Signal (no fresh cross)")

        # 4. VOLUME: Volume > 20-day average (institutional participation)
        vol      = latest.get('Volume', 0)
        vol_sma  = latest.get('Vol_SMA_20', np.nan)
        conditions['volume'] = bool(not np.isnan(vol_sma) and vol_sma > 0 and vol > vol_sma)
        vol_ratio = (vol / vol_sma) if (not np.isnan(vol_sma) and vol_sma > 0) else 0
        conditions['volume_detail'] = f"Volume {vol_ratio:.1f}x 20D avg {'✅' if conditions['volume'] else '⬇'}"

        score = sum([conditions['trend'], conditions['rsi'], conditions['macd'], conditions['volume']])

        # Signal classification
        if score == 4:
            signal = "STRONG BUY"
        elif score == 3:
            signal = "HIGH PROB BUY"
        elif score == 2:
            signal = "WATCH"
        else:
            signal = "NO SIGNAL"

        # Entry / Exit conditions
        entry_reasons = []
        if conditions['trend']:  entry_reasons.append("Above 200 EMA")
        if conditions['rsi']:    entry_reasons.append(f"RSI {rsi:.1f} turning up")
        if conditions['macd']:   entry_reasons.append("MACD crossover")
        if conditions['volume']: entry_reasons.append(f"Volume {vol_ratio:.1f}x avg")

        exit_conditions = []
        if not np.isnan(rsi) and rsi > 70: exit_conditions.append(f"RSI overbought ({rsi:.1f}")
        if macd_bull and not macd_cross:   exit_conditions.append("Watch MACD for bearish cross")
        ema20 = latest.get('EMA_20', np.nan)
        if not np.isnan(ema20): exit_conditions.append(f"Exit if price < EMA20 ₹{ema20:.2f}")

        return {
            "score": score,
            "signal": signal,
            "conditions": conditions,
            "rsi": round(rsi, 1) if not np.isnan(rsi) else None,
            "macd_cross": macd_cross,
            "vol_ratio": round(vol_ratio, 1),
            "entry_reason": " | ".join(entry_reasons) if entry_reasons else "No entry conditions met",
            "exit_reason": " | ".join(exit_conditions) if exit_conditions else "Monitor RSI > 70 or MACD bearish cross"
        }

    def calculate_fo_signals(self, df):
        """
        Calculates high-probability F&O Buy Call/Put signals.
        Combines Trend, Momentum, Volatility, Volume, and Candlestick patterns.
        """
        if df.empty or len(df) < 200:
            return {"signal": "INSUFFICIENT DATA", "score": 0, "type": "Neutral", "reasons": [], "confidence": 0}

        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        # 1. Trend Filter (EMA 200)
        ema_200 = latest.get('EMA_200', latest['Close'])
        is_uptrend = latest['Close'] > ema_200
        is_downtrend = latest['Close'] < ema_200

        # 2. Momentum (RSI & MACD)
        rsi = latest.get('RSI', 50)
        prev_rsi = prev.get('RSI', 50)
        macd = latest.get('MACD', 0)
        sig = latest.get('Signal_Line', 0)
        prev_macd = prev.get('MACD', 0)
        prev_sig = prev.get('Signal_Line', 0)

        macd_bull_cross = macd > sig and prev_macd <= prev_sig
        macd_bear_cross = macd < sig and prev_macd >= prev_sig
        
        rsi_bullish = rsi > 50 and rsi > prev_rsi
        rsi_bearish = rsi < 50 and rsi < prev_rsi

        # 3. Volatility (Bollinger Bands)
        bb_upper = latest.get('BB_Upper', 0)
        bb_lower = latest.get('BB_Lower', 0)
        bb_mid = latest.get('BB_Middle', 0)
        
        near_upper = latest['Close'] >= bb_upper * 0.98
        near_lower = latest['Close'] <= bb_lower * 1.02
        
        # 4. Volume
        vol_sma = latest.get('Vol_SMA_20', 1)
        volume_spike = latest['Volume'] > vol_sma * 1.5

        # 5. Candlestick Patterns
        patterns = self.detect_candlestick_patterns(df)
        bullish_pattern = any(p['type'] == 'bullish' for p in patterns)
        bearish_pattern = any(p['type'] == 'bearish' for p in patterns)

        # Signal Logic
        score = 0
        reasons = []
        
        # Call Signal (Bullish) logic
        if is_uptrend:
            score += 20
            reasons.append("Price above EMA 200 (Uptrend)")
        if macd_bull_cross:
            score += 30
            reasons.append("MACD Bullish Crossover")
        elif macd > sig:
            score += 10
            reasons.append("MACD is Bullish")
            
        if rsi_bullish:
            score += 20
            reasons.append(f"RSI Strength ({rsi:.1f})")
        if bullish_pattern:
            score += 15
            reasons.append("Bullish Candlestick Pattern")
        if volume_spike:
            score += 15
            reasons.append("Volume Spike Confirmation")
        if near_lower and latest['Close'] > prev['Close']:
            score += 10
            reasons.append("Bounced from BB Lower Band")

        # Put Signal (Bearish) logic
        put_score = 0
        put_reasons = []
        if is_downtrend:
            put_score += 20
            put_reasons.append("Price below EMA 200 (Downtrend)")
        if macd_bear_cross:
            put_score += 30
            put_reasons.append("MACD Bearish Crossover")
        elif macd < sig:
            put_score += 10
            put_reasons.append("MACD is Bearish")
            
        if rsi_bearish:
            put_score += 20
            put_reasons.append(f"RSI Weakness ({rsi:.1f})")
        if bearish_pattern:
            put_score += 15
            put_reasons.append("Bearish Candlestick Pattern")
        if volume_spike:
            put_score += 15
            put_reasons.append("Volume Spike Confirmation")
        if near_upper and latest['Close'] < prev['Close']:
            put_score += 10
            put_reasons.append("Rejected from BB Upper Band")

        # Determine Final Signal
        if score >= 60 and score > put_score:
            return {
                "signal": "BUY CALL",
                "type": "Bullish",
                "score": score,
                "reasons": reasons,
                "confidence": min(score, 100),
                "pattern": ", ".join([p['pattern'] for p in patterns if p['type'] == 'bullish']) if bullish_pattern else "None"
            }
        elif put_score >= 60 and put_score > score:
            return {
                "signal": "BUY PUT",
                "type": "Bearish",
                "score": put_score,
                "reasons": put_reasons,
                "confidence": min(put_score, 100),
                "pattern": ", ".join([p['pattern'] for p in patterns if p['type'] == 'bearish']) if bearish_pattern else "None"
            }
        else:
            return {
                "signal": "WAIT / NO SIGNAL",
                "type": "Neutral",
                "score": max(score, put_score),
                "reasons": ["Indicators are mixed or momentum is weak."],
                "confidence": max(score, put_score)
            }

    def get_fo_performance_comparison(self, df, days=15):
        """
        Calculates historical F&O signals and compares them with actual price changes 
        over the last N trading days.
        """
        if df.empty or len(df) < 200 + days:
            return []

        results = []
        # Current price for calculating the "total" change since the signal
        current_price = df['Close'].iloc[-1]

        # Iterate through the last 'days' periods
        for i in range(len(df) - days, len(df)):
            # Slice df ending at i (inclusive)
            sub_df = df.iloc[:i+1]
            date = df.index[i].strftime('%Y-%m-%d')
            signal_res = self.calculate_fo_signals(sub_df)
            
            price_at_signal = df['Close'].iloc[i]
            # Change since signal day to Today
            actual_change_pct = ((current_price / price_at_signal) - 1) * 100
            
            # Determine success: 
            # BUY CALL is a success if price went up
            # BUY PUT is a success if price went down
            success = False
            if signal_res['signal'] == "BUY CALL" and actual_change_pct > 0:
                success = True
            elif signal_res['signal'] == "BUY PUT" and actual_change_pct < 0:
                success = True
            elif signal_res['signal'] == "WAIT / NO SIGNAL":
                success = None # Neutral
                
            results.append({
                "Date": date,
                "Price": round(price_at_signal, 2),
                "Signal": signal_res['signal'],
                "Confidence": f"{signal_res['confidence']}%",
                "Actual Change %": round(actual_change_pct, 2),
                "Outcome": "✅ Success" if success is True else "❌ Failure" if success is False else "➖ Neutral"
            })
            
        return results

    def get_strike_recommendations(self, symbol, price, signal_type):
        """
        Recommends specific F&O strike prices (ATM/OTM) based on current price.
        """
        if signal_type == "Neutral" or price <= 0:
            return []

        # 1. Determine Strike Step
        step = 50 # Default
        sym = symbol.upper()
        if "^NSEI" in sym or "NIFTY_50" in sym or "NIFTY-50" in sym:
            step = 50
        elif "^NSEBANK" in sym or "BANKNIFTY" in sym:
            step = 100
        elif "FIN_SERVICE" in sym or "FINNIFTY" in sym:
            step = 50
        elif "MIDCAP" in sym:
            step = 25
        else: # Stocks
            if price < 100: step = 2.5
            elif price < 500: step = 5
            elif price < 1000: step = 10
            elif price < 2500: step = 20
            else: step = 50

        # 2. Calculate ATM Strike
        atm = round(price / step) * step
        
        recommendations = []
        if "CALL" in signal_type:
            # For Call, buy ATM or slightly OTM (higher strikes)
            otm1 = atm + step
            otm2 = atm + (2 * step)
            recommendations = [
                {"strike": f"{int(atm) if atm % 1 == 0 else atm} CE", "label": "ATM (Aggressive)"},
                {"strike": f"{int(otm1) if otm1 % 1 == 0 else otm1} CE", "label": "OTM 1 (Moderately Safe)"},
                {"strike": f"{int(otm2) if otm2 % 1 == 0 else otm2} CE", "label": "OTM 2 (Safe)"}
            ]
        elif "PUT" in signal_type:
            # For Put, buy ATM or slightly OTM (lower strikes)
            otm1 = atm - step
            otm2 = atm - (2 * step)
            recommendations = [
                {"strike": f"{int(atm) if atm % 1 == 0 else atm} PE", "label": "ATM (Aggressive)"},
                {"strike": f"{int(otm1) if otm1 % 1 == 0 else otm1} PE", "label": "OTM 1 (Moderately Safe)"},
                {"strike": f"{int(otm2) if otm2 % 1 == 0 else otm2} PE", "label": "OTM 2 (Safe)"}
            ]
            
        return recommendations

    def calculate_mean_reversion_score(self, df):
        """Identifies dip-buying opportunities using Bollinger Bands and RSI."""
        if df.empty or len(df) < 50:
            return {"score": 0, "signal": "INSUFFICIENT DATA"}

        latest = df.iloc[-1]
        
        score = 0
        conditions = []
        
        # 1. Price near or below Lower Bollinger Band
        bb_lower = latest.get('BB_Lower', np.nan)
        if not np.isnan(bb_lower) and latest['Close'] <= bb_lower * 1.01:
            score += 2
            conditions.append("Price at BB Lower")
            
        # 2. RSI Oversold (< 35)
        rsi = latest.get('RSI', np.nan)
        if not np.isnan(rsi) and rsi < 35:
            score += 1
            conditions.append(f"RSI Oversold ({rsi:.1f})")
            
        # 3. Volume spike on the dip
        vol_sma = latest.get('Vol_SMA_20', 0)
        if vol_sma > 0 and latest['Volume'] > vol_sma * 1.5:
            score += 1
            conditions.append("Volume Support")

        signal = "NO SIGNAL"
        if score >= 3: signal = "STRONG MEAN REVERSION"
        elif score >= 2: signal = "WATCH FOR REBOUND"
        
        return {
            "score": score,
            "signal": signal,
            "entry_reason": " | ".join(conditions) if conditions else "Normal conditions",
            "exit_reason": "Exit at BB Middle or RSI > 60"
        }

    def calculate_momentum_score(self, df):
        """Identifies strong trend-following opportunities."""
        if df.empty or len(df) < 50:
            return {"score": 0, "signal": "INSUFFICIENT DATA"}

        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        score = 0
        conditions = []
        
        # 1. Price above all major SMAs
        sma20 = latest.get('EMA_20', np.nan)
        sma50 = latest.get('SMA_50', np.nan)
        if not np.isnan(sma20) and not np.isnan(sma50) and latest['Close'] > sma20 > sma50:
            score += 2
            conditions.append("Stacked EMA/SMA")
            
        # 2. MACD Histogram increasing
        hist = latest.get('MACD_Hist', 0)
        prev_hist = prev.get('MACD_Hist', 0)
        if hist > prev_hist > 0:
            score += 1
            conditions.append("Rising Momentum")
            
        # 3. RSI in Bullish Zone (55 - 70)
        rsi = latest.get('RSI', np.nan)
        if not np.isnan(rsi) and 55 <= rsi <= 72:
            score += 1
            conditions.append(f"RSI Strength ({rsi:.1f})")

        signal = "NO SIGNAL"
        if score >= 3: signal = "MOMENTUM SURGE"
        elif score >= 2: signal = "TREND UP"
        
        return {
            "score": score,
            "signal": signal,
            "entry_reason": " | ".join(conditions) if conditions else "Neutral momentum",
            "exit_reason": "Exit if RSI > 75 or Price < EMA20"
        }

    def calculate_performance_metrics(self, trades_df):
        """Computes advanced risk/reward metrics for a strategy backtest."""
        if trades_df.empty:
            return {}
            
        returns = trades_df['return'] / 100
        total_ret = (1 + returns).prod() - 1
        win_rate = (returns > 0).mean() * 100
        
        # Max Drawdown
        equity_curve = (1 + returns).cumprod()
        peak = equity_curve.cummax()
        drawdown = (equity_curve - peak) / peak
        max_dd = drawdown.min() * 100
        
        # Sharpe Ratio (Simplified Daily estimate)
        std = returns.std()
        sharpe = (returns.mean() / std * np.sqrt(252)) if std != 0 else 0
        
        return {
            "Total Return %": round(total_ret * 100, 2),
            "Win Rate %": round(win_rate, 2),
            "Max Drawdown %": round(max_dd, 2),
            "Sharpe Ratio": round(sharpe, 2),
            "Avg Trade %": round(returns.mean() * 100, 2),
            "Profit Factor": round(abs(returns[returns > 0].sum() / returns[returns < 0].sum()), 2) if returns[returns < 0].sum() != 0 else np.inf
        }

    def detect_candlestick_patterns(self, df):
        """Detects common candlestick reversal patterns in recent candles."""
        if df.empty or len(df) < 3:
            return []

        patterns = []
        last  = df.iloc[-1]
        prev1 = df.iloc[-2]
        prev2 = df.iloc[-3]

        body      = abs(last['Close'] - last['Open'])
        candle_range = last['High'] - last['Low']
        if candle_range == 0:
            return []

        upper_wick = last['High'] - max(last['Close'], last['Open'])
        lower_wick = min(last['Close'], last['Open']) - last['Low']

        # Hammer: small body near top, long lower wick (>= 2× body), bullish if red-to-green
        if (lower_wick >= 2 * body and upper_wick <= 0.3 * body and
                body <= 0.3 * candle_range and last['Close'] >= last['Open']):
            patterns.append({"pattern": "Hammer", "type": "bullish", "emoji": "🔨"})

        # Shooting Star: small body near bottom, long upper wick — bearish
        if (upper_wick >= 2 * body and lower_wick <= 0.3 * body and
                body <= 0.3 * candle_range and last['Close'] < last['Open']):
            patterns.append({"pattern": "Shooting Star", "type": "bearish", "emoji": "⭐"})

        # Bullish Engulfing: prev candle red, current candle green and engulfs it
        prev1_body = abs(prev1['Close'] - prev1['Open'])
        last_body  = abs(last['Close'] - last['Open'])
        if (prev1['Close'] < prev1['Open'] and  # prev was bearish
                last['Close'] > last['Open'] and    # current is bullish
                last['Open'] <= prev1['Close'] and
                last['Close'] >= prev1['Open'] and
                last_body > prev1_body):
            patterns.append({"pattern": "Bullish Engulfing", "type": "bullish", "emoji": "🟢"})

        # Bearish Engulfing: prev candle green, current candle red and engulfs
        if (prev1['Close'] > prev1['Open'] and
                last['Close'] < last['Open'] and
                last['Open'] >= prev1['Close'] and
                last['Close'] <= prev1['Open'] and
                last_body > prev1_body):
            patterns.append({"pattern": "Bearish Engulfing", "type": "bearish", "emoji": "🔴"})

        # Morning Star: red → doji/small → green (3-candle reversal)
        p2_bearish = prev2['Close'] < prev2['Open']
        p1_small   = abs(prev1['Close'] - prev1['Open']) < 0.3 * (prev1['High'] - prev1['Low'] + 0.001)
        l_bullish  = last['Close'] > last['Open'] and last['Close'] > (prev2['Open'] + prev2['Close']) / 2
        if p2_bearish and p1_small and l_bullish:
            patterns.append({"pattern": "Morning Star", "type": "bullish", "emoji": "🌟"})

        # Evening Star: green → doji/small → red
        p2_bullish = prev2['Close'] > prev2['Open']
        l_bearish  = last['Close'] < last['Open'] and last['Close'] < (prev2['Open'] + prev2['Close']) / 2
        if p2_bullish and p1_small and l_bearish:
            patterns.append({"pattern": "Evening Star", "type": "bearish", "emoji": "🌙"})

        return patterns

    def run_strategy_scan(self, nifty_data, fetcher, strategy_name="Combo Strategy", sample_size=150, industry="All"):
        """Multi-threaded strategy scanner. Supports Combo, Mean Reversion, and Momentum."""
        import concurrent.futures

        if industry != "All" and 'Industry' in nifty_data.columns:
            nifty_data = nifty_data[nifty_data['Industry'] == industry]

        if nifty_data.empty:
            return pd.DataFrame()

        scan_universe = nifty_data.sample(min(sample_size, len(nifty_data)))
        results = []

        def process_ticker(row):
            ticker = row['Symbol']
            try:
                df = fetcher.get_historical_data(ticker, period="1y")
                if df.empty or len(df) < 60:
                    return None

                df = self.calculate_indicators(df)
                
                # Dynamic Strategy Scoring
                if strategy_name == "Mean Reversion":
                    strat_res = self.calculate_mean_reversion_score(df)
                    min_score_threshold = 2
                elif strategy_name == "Momentum Scalper":
                    strat_res = self.calculate_momentum_score(df)
                    min_score_threshold = 2
                else: # Default: Combo Strategy
                    strat_res = self.calculate_combo_score(df)
                    min_score_threshold = 2

                if strat_res['score'] < min_score_threshold:
                    return None

                patterns = self.detect_candlestick_patterns(df)
                pattern_str = " ".join([f"{p['emoji']}{p['pattern']}" for p in patterns]) if patterns else "—"

                latest  = df.iloc[-1]
                prev    = df.iloc[-2]
                chg_pct = ((latest['Close'] / prev['Close']) - 1) * 100

                # Trend detection
                sma50  = latest.get('SMA_50',  np.nan)
                sma200 = latest.get('SMA_200', np.nan)
                trend_label = "—"
                if not any(np.isnan([sma50, sma200])):
                    golden_cross = sma50 > sma200 and df['SMA_50'].iloc[-50:-1].mean() <= df['SMA_200'].iloc[-50:-1].mean() + 1
                    trend_label  = "🟡 Golden Cross" if golden_cross else ("📈 Uptrend" if sma50 > sma200 else "📉 Downtrend")

                return {
                    "Symbol":      ticker,
                    "Company":     row.get('Company Name', ticker),
                    "Industry":    row.get('Industry', 'Unknown'),
                    "Score":       strat_res['score'],
                    "Signal":      strat_res['signal'],
                    "Price":       round(latest['Close'], 2),
                    "24h Chg %":   round(chg_pct, 2),
                    "RSI":         round(latest.get('RSI', 0), 1),
                    "Trend":       trend_label,
                    "Pattern":     pattern_str,
                    "Entry":       strat_res.get('entry_reason', ''),
                    "Exit Watch":  strat_res.get('exit_reason', ''),
                }
            except:
                return None

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(process_ticker, row): row for _, row in scan_universe.iterrows()}
            for future in concurrent.futures.as_completed(futures):
                res = future.result()
                if res:
                    results.append(res)

        if not results:
            return pd.DataFrame()

        df_out = pd.DataFrame(results)
        df_out = df_out.sort_values(by=['Score'], ascending=False).reset_index(drop=True)
        return df_out

    def get_indicator_summary(self, df):
        """Returns a structured summary dict of all 5 indicators for the indicator panel UI."""
        if df.empty or len(df) < 26:
            return {}

        latest = df.iloc[-1]
        prev   = df.iloc[-2]

        summary = {}

        # --- SMA Crossover ---
        sma50  = latest.get('SMA_50',  np.nan)
        sma200 = latest.get('SMA_200', np.nan)
        if not any(np.isnan([sma50, sma200])):
            cross_status = "Golden Cross 🟡" if sma50 > sma200 else "Death Cross 💀"
            cross_color  = "#f59e0b"           if sma50 > sma200 else "#ef4444"
            summary['sma'] = {
                "label": "SMA 50 vs 200 Crossover",
                "status": cross_status,
                "color": cross_color,
                "sma50":  round(sma50,  2),
                "sma200": round(sma200, 2),
                "signal": "BUY" if sma50 > sma200 else "SELL",
                "detail": f"SMA50 ₹{sma50:.2f} {'>' if sma50 > sma200 else '<'} SMA200 ₹{sma200:.2f}"
            }

        # --- RSI ---
        rsi = latest.get('RSI', np.nan)
        if not np.isnan(rsi):
            if rsi < 30:
                rsi_zone, rsi_color, rsi_signal = "Oversold", "#16a34a", "BUY"
            elif rsi > 70:
                rsi_zone, rsi_color, rsi_signal = "Overbought", "#dc2626", "SELL"
            elif 40 <= rsi <= 55:
                rsi_zone, rsi_color, rsi_signal = "Buy Zone", "#00d09c", "WATCH BUY"
            else:
                rsi_zone, rsi_color, rsi_signal = "Neutral", "#6b7280", "HOLD"
            summary['rsi'] = {
                "label": "RSI (14)",
                "value": round(rsi, 1),
                "zone": rsi_zone,
                "color": rsi_color,
                "signal": rsi_signal,
                "detail": f"RSI = {rsi:.1f} → {rsi_zone}"
            }

        # --- VWAP ---
        vwap  = latest.get('VWAP', np.nan)
        price = latest['Close']
        if not np.isnan(vwap):
            above = price > vwap
            summary['vwap'] = {
                "label": "VWAP",
                "value": round(vwap, 2),
                "price": round(price, 2),
                "above": above,
                "color": "#16a34a" if above else "#dc2626",
                "signal": "Bullish" if above else "Bearish",
                "detail": f"Price ₹{price:.2f} {'above' if above else 'below'} VWAP ₹{vwap:.2f}"
            }

        # --- MACD ---
        macd     = latest.get('MACD', np.nan)
        sig      = latest.get('Signal_Line', np.nan)
        prev_macd= prev.get('MACD', np.nan)
        prev_sig = prev.get('Signal_Line', np.nan)
        hist    = latest.get('MACD_Hist', np.nan)
        if not any(np.isnan([macd, sig])):
            is_bull   = macd > sig
            fresh_cross = (not any(np.isnan([prev_macd, prev_sig])) and
                           macd > sig and prev_macd <= prev_sig)
            status   = ("🚀 Fresh Bullish Crossover" if fresh_cross else
                        ("📈 Bullish (above signal)" if is_bull else "📉 Bearish (below signal)"))
            summary['macd'] = {
                "label": "MACD (12/26/9)",
                "macd": round(macd, 4),
                "signal_line": round(sig, 4),
                "histogram": round(hist, 4) if not np.isnan(hist) else 0,
                "bullish": is_bull,
                "fresh_cross": fresh_cross,
                "status": status,
                "color": "#16a34a" if is_bull else "#dc2626",
                "signal": "BUY" if fresh_cross else ("HOLD" if is_bull else "SELL")
            }

        # --- Bollinger Bands ---
        bb_upper  = latest.get('BB_Upper',  np.nan)
        bb_lower  = latest.get('BB_Lower',  np.nan)
        bb_middle = latest.get('BB_Middle', np.nan)
        bb_width  = latest.get('BB_Width',  np.nan)
        if not any(np.isnan([bb_upper, bb_lower, bb_middle])):
            if price >= bb_upper * 0.99:
                bb_pos, bb_sig, bb_col = "Near Upper Band", "SELL", "#dc2626"
            elif price <= bb_lower * 1.01:
                bb_pos, bb_sig, bb_col = "Near Lower Band", "BUY", "#16a34a"
            else:
                pct = (price - bb_lower) / (bb_upper - bb_lower) * 100
                bb_pos, bb_sig, bb_col = f"Mid Band ({pct:.0f}%)", "NEUTRAL", "#6b7280"
            summary['bollinger'] = {
                "label": "Bollinger Bands (20, ±2σ)",
                "upper": round(bb_upper, 2),
                "middle": round(bb_middle, 2),
                "lower": round(bb_lower, 2),
                "width_pct": round(bb_width, 2) if not np.isnan(bb_width) else 0,
                "position": bb_pos,
                "color": bb_col,
                "signal": bb_sig,
                "detail": f"Upper ₹{bb_upper:.2f} | Mid ₹{bb_middle:.2f} | Lower ₹{bb_lower:.2f}"
            }

        return summary

    def get_strategic_signals(self, df):
        """Calculates specific Entry and Exit price levels."""
        if df.empty or len(df) < 50:
            return {"entry": "N/A", "exit": "N/A", "reason": "Insufficient Data"}
        
        latest = df.iloc[-1]
        # Support/Resistance based on recent 50-day low/high
        support = df['Low'].tail(50).min()
        resistance = df['High'].tail(50).max()
        
        current_price = latest['Close']
        
        # Entry logic: Near support OR MACD Golden Cross
        entry_price = round(support * 1.02, 2) # 2% above support
        # Exit logic: Near resistance OR RSI > 75
        exit_price = round(resistance * 0.98, 2) # 2% below resistance
        
        signals = {
            "entry": entry_price,
            "exit": exit_price,
            "current": round(current_price, 2)
        }
        
        if current_price <= entry_price:
            signals["status"] = "ENTRY ZONE"
        elif current_price >= exit_price:
            signals["status"] = "EXIT ZONE"
        else:
            signals["status"] = "WAITING"
            
        return signals

    def identify_high_potential_stocks(self, nifty_data, fetcher, cap_type="Small"):
        """Scans for potential 'Multibaggers' in Small/Mid/Penny categories."""
        potentials = []
        # Sample scan (performance limit)
        scan_list = nifty_data.sample(min(100, len(nifty_data))) 
        
        for _, row in scan_list.iterrows():
            ticker = row['Symbol']
            stock = yf.Ticker(ticker)
            try:
                info = stock.info
                m_cap = info.get('marketCap', 0)
                
                # Market Cap Check (Approx in INR Cr) - yfinance returns USD or INR? 
                # Usually it's local currency for Indian stocks.
                # Mid Cap: 5,000 to 20,000 Cr | Small Cap: < 5,000 Cr | Penny: < 500 Cr
                if cap_type == "Penny" and m_cap > 5000000000: continue
                if cap_type == "Small" and (m_cap < 5000000000 or m_cap > 50000000000): continue
                if cap_type == "Mid" and (m_cap < 50000000000 or m_cap > 200000000000): continue
                
                df = fetcher.get_historical_data(ticker, period="2y")
                if df.empty or len(df) < 250: continue
                
                growth = (df['Close'].iloc[-1] / df['Close'].iloc[0] - 1) * 100
                score = growth / (df['Close'].pct_change().std() * 100)
                
                if growth > 50: # Looking for high growth potential
                    potentials.append({
                        'Symbol': ticker, 'Company': row['Company Name'],
                        'Industry': row['Industry'], 'Market Cap': f"₹{round(m_cap/1e7, 2)} Cr",
                        '2Y Growth': f"{round(growth, 1)}%", 'Quality Score': round(score, 1)
                    })
            except: continue
        
        if not potentials:
            return pd.DataFrame()
            
        return pd.DataFrame(potentials).sort_values(by='Quality Score', ascending=False)

    def get_formula_reference(self):
        """Returns the formulas and explanations for the indicators used."""
        return {
            "RSI (Relative Strength Index)": {
                "Formula": "100 - (100 / (1 + RS)) where RS = (Avg Gain / Avg Loss)",
                "Explanation": "Measures the speed and change of price movements. Below 30 is Oversold, Above 70 is Overbought."
            },
            "MACD (Moving Average Convergence Divergence)": {
                "Formula": "12 EMA - 26 EMA [Signal = 9 EMA of MACD]",
                "Explanation": "A trend-following momentum indicator that shows the relationship between two moving averages."
            },
            "SMA (Simple Moving Average)": {
                "Formula": "Sum(Price, N) / N",
                "Explanation": "Smooths out price data by creating a constantly updated average price over 'N' periods."
            },
            "Strategic Entry": {
                "Formula": "Recent Support * 1.02",
                "Explanation": "Entry point is calculated at 2% above the 50-day low (Support)."
            },
            "Strategic Exit": {
                "Formula": "Recent Resistance * 0.98",
                "Explanation": "Exit point is calculated at 2% below the 50-day high (Resistance)."
            },
            "Volume Breakout": {
                "Formula": "Price > 50D High AND Volume > 2x Vol_SMA_20",
                "Explanation": "Identifies strong price movements supported by high institutional volume."
            },
            "Beta (Volatility Index)": {
                "Formula": "Covariance(Stock, Market) / Variance(Market)",
                "Explanation": "Measures sensitivity to market moves. > 1 is aggressive, < 1 is defensive."
            }
        }

    def calculate_risk_metrics(self, stock_df, market_df):
        """Calculates Beta and Correlation relative to the market index."""
        if stock_df.empty or market_df.empty:
            return {"beta": "N/A", "correlation": "N/A"}
        
        # Align data on dates
        combined = pd.concat([stock_df['Close'].pct_change(), market_df['Close'].pct_change()], axis=1).dropna()
        combined.columns = ['Stock', 'Market']
        
        if len(combined) < 20:
            return {"beta": "N/A", "correlation": "N/A"}
            
        correlation = combined['Stock'].corr(combined['Market'])
        
        # Beta calculation: Covariance(S, M) / Variance(M)
        covariance = combined.cov().iloc[0, 1]
        market_variance = combined['Market'].var()
        beta = covariance / market_variance if market_variance != 0 else 0
        
        return {
            "beta": round(beta, 2),
            "correlation": round(correlation, 2)
        }

    def detect_breakout(self, df):
        """Detects if a high-volume breakout is occurring."""
        if df.empty or len(df) < 50:
            return {"status": False, "type": "None"}
        
        latest = df.iloc[-1]
        prev_resistance = df['High'].tail(50).iloc[:-1].max()
        
        price_breakout = latest['Close'] > prev_resistance
        volume_spike = latest['Volume'] > (df['Vol_SMA_20'].iloc[-1] * 2.0)
        
        if price_breakout and volume_spike:
            return {"status": True, "type": "BULLISH BREAKOUT", "reason": "Price > 50D High + 2x Vol Spike"}
        elif latest['Close'] < df['Low'].tail(50).iloc[:-1].min() and volume_spike:
            return {"status": True, "type": "BEARISH BREAKDOWN", "reason": "Price < 50D Low + 2x Vol Spike"}
            
        return {"status": False, "type": "None"}

    def backtest_strategy(self, df):
        """Simulates historical strategy performance (Buy near support, Sell near resistance)."""
        if df.empty or len(df) < 100:
            return {"win_rate": 0, "total_return": 0, "trades": []}

        trades = []
        position = None # None, or {"entry_price": X, "entry_date": Y}
        
        # Iterate from the point we have enough data for 50-day windows
        for i in range(50, len(df)):
            current_day = df.iloc[i]
            window = df.iloc[i-50:i]
            
            support = window['Low'].min()
            resistance = window['High'].max()
            
            entry_trigger = support * 1.02
            exit_trigger = resistance * 0.98
            
            # Logic: If no position, look for entry
            if position is None:
                if current_day['Low'] <= entry_trigger:
                    position = {
                        "entry_price": entry_trigger,
                        "entry_date": df.index[i].strftime('%Y-%m-%d')
                    }
            # Logic: If in position, look for exit
            else:
                if current_day['High'] >= exit_trigger:
                    profit_pct = (exit_trigger / position['entry_price'] - 1) * 100
                    trades.append({
                        "id": len(trades) + 1,
                        "entry": position['entry_date'],
                        "exit": df.index[i].strftime('%Y-%m-%d'),
                        "return": round(profit_pct, 2)
                    })
                    position = None
        
        if not trades:
            return {"win_rate": 0, "total_return": 0, "trades": []}
            
        win_rate = (len([t for t in trades if t['return'] > 0]) / len(trades)) * 100
        total_return = sum([t['return'] for t in trades])
        
        return {
            "win_rate": round(win_rate, 1),
            "total_return": round(total_return, 1),
            "trades": trades[-5:] # Return last 5 trades for UI
        }

    def analyze_portfolio(self, portfolio_df, fetcher):
        """Analyzes a portfolio of stocks and provides buy/hold/sell recommendations."""
        results = []
        portfolio_beta_sum = 0
        valid_stocks = 0
        
        # Get market data for beta (6mo by default for risk profile)
        market_data = fetcher.get_historical_data("^NSEI", period="6mo")
        
        for _, row in portfolio_df.iterrows():
            # Support both 'Symbol' and 'Ticker' column names
            ticker = str(row.get('Symbol', row.get('Ticker', ''))).strip()
            if not ticker or ticker == 'nan': continue
            
            # Clean ticker suffix
            if not ticker.endswith('.NS') and not ticker.endswith('.BO'):
                ticker += ".NS"
            
            df = fetcher.get_historical_data(ticker, period="1y")
            if df.empty or len(df) < 50: continue
            
            df = self.calculate_indicators(df)
            signals = self.get_strategic_signals(df)
            risk = self.calculate_risk_metrics(df, market_data)
            
            # Decision Logic
            decision = "HOLD"
            if signals['status'] == 'ENTRY ZONE': decision = "BUY / ADD"
            elif signals['status'] == 'EXIT ZONE': decision = "SELL / REDUCE"
            
            results.append({
                "Symbol": ticker,
                "Price": signals['current'],
                "Action": decision,
                "Beta": risk['beta'],
                "RSI": round(df['RSI'].iloc[-1], 1),
                "Trend": "Bullish" if df['Close'].iloc[-1] > df['SMA_50'].iloc[-1] else "Bearish"
            })
            
            if isinstance(risk['beta'], (int, float)):
                portfolio_beta_sum += risk['beta']
                valid_stocks += 1
                
        avg_beta = round(portfolio_beta_sum / valid_stocks, 2) if valid_stocks > 0 else "N/A"
        
        return {
            "summary_df": pd.DataFrame(results),
            "avg_beta": avg_beta,
            "count": len(results)
        }

    def get_protection_recommendations(self, portfolio_beta, fetcher):
        """Recommends defensive stocks to balance a high-beta portfolio."""
        # Predefined defensive safe-havens
        defensive_list = [
            'HINDUNILVR.NS', 'ITC.NS', 'NESTLEIND.NS', 'BRITANNIA.NS', # FMCG
            'SUNPHARMA.NS', 'DRREDDY.NS', 'CIPLA.NS', # Pharma
            'POWERGRID.NS', 'NTPC.NS' # Utilities
        ]
        
        market_data = fetcher.get_historical_data("^NSEI", period="1y")
        recommendations = []
        
        for ticker in defensive_list:
            df = fetcher.get_historical_data(ticker, period="1y")
            if df.empty or len(df) < 50: continue
            
            risk = self.calculate_risk_metrics(df, market_data)
            beta = risk.get('beta', 2.0)
            
            # Only suggest if Beta is significantly lower than average (Defensive)
            if isinstance(beta, (int, float)) and beta < 0.8:
                df = self.calculate_indicators(df)
                latest = df.iloc[-1]
                
                # Check for healthy entry (not highly overbought)
                if latest['RSI'] < 65:
                    recommendations.append({
                        "Symbol": ticker,
                        "Type": "Defensive / Stabilizer",
                        "Beta": beta,
                        "RSI": round(latest['RSI'], 1),
                        "Reason": "Low volatility; holds value during market declines."
                    })
            if len(recommendations) >= 3: break
            
        return recommendations

    def run_market_scan(self, nifty_data, fetcher):
        """Scans the market for high-probability signals using multi-threading."""
        import concurrent.futures
        
        # Limit scan for performance in Streamlit context, but can be scaled
        scan_universe = nifty_data.sample(min(150, len(nifty_data)))
        results = []
        
        def process_ticker(row):
            ticker = row['Symbol']
            try:
                df = fetcher.get_historical_data(ticker, period="1y")
                if df.empty or len(df) < 50: return None
                
                df = self.calculate_indicators(df)
                latest = df.iloc[-1]
                prev = df.iloc[-2]
                
                # Signal Logic
                signal = "HOLD"
                strength = "Low"
                
                # 1. Critical Buy: Bullish Trend + MACD Cross + Oversold RSI
                if (latest['Close'] > latest['SMA_50'] and 
                    latest['MACD'] > latest['Signal_Line'] and prev['MACD'] <= prev['Signal_Line'] and
                    latest['RSI'] < 45):
                    signal = "CRITICAL BUY"
                    strength = "High"
                
                # 2. Strong Buy: MACD Cross + Growing Vol
                elif (latest['MACD'] > latest['Signal_Line'] and prev['MACD'] <= prev['Signal_Line'] and
                      latest['Volume'] > df['Vol_SMA_20'].iloc[-1]):
                    signal = "STRONG BUY"
                    strength = "Medium"
                    
                # 3. Urgent Sell: Resistance Rejection + RSI Overbought
                elif (latest['RSI'] > 75 or (latest['Close'] < latest['SMA_50'] and prev['Close'] >= latest['SMA_50'])):
                    signal = "URGENT SELL"
                    strength = "High"

                if signal != "HOLD":
                    # Determine Hold Period
                    hold_period = "N/A"
                    if signal == "CRITICAL BUY": hold_period = "4-8 Weeks"
                    elif signal == "STRONG BUY": hold_period = "1-3 Weeks"

                    return {
                        "Symbol": ticker,
                        "Company": row['Company Name'],
                        "Signal": signal,
                        "Hold Period": hold_period,
                        "Strength": strength,
                        "Price": round(latest['Close'], 2),
                        "RSI": round(latest['RSI'], 1),
                        "24h Change": f"{round(((latest['Close']/prev['Close'])-1)*100, 2)}%"
                    }
            except: pass
            return None

        # Multi-threaded execution for speed
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            future_to_ticker = {executor.submit(process_ticker, row): row for _, row in scan_universe.iterrows()}
            for future in concurrent.futures.as_completed(future_to_ticker):
                res = future.result()
                if res: results.append(res)
                
        return pd.DataFrame(results)

    def get_pros_cons(self, ticker, df, fundamentals=None, risk_metrics=None):
        """Generates Pros and Cons for a stock based on technicals, fundamentals, and risk."""
        if df.empty: return {"pros": [], "cons": ["No data"]}
        
        latest = df.iloc[-1]
        df_calc = self.calculate_indicators(df)
        
        pros = []
        cons = []
        
        # Technical Logic
        if latest['Close'] > df_calc['SMA_50'].iloc[-1]: 
            pros.append({
                "title": "Strong Bullish Trend",
                "explanation": f"Price (₹{round(latest['Close'], 2)}) is comfortably above the 50-day SMA (₹{round(df_calc['SMA_50'].iloc[-1], 2)}), indicating long-term upward momentum."
            })
        else: 
            cons.append({
                "title": "Short-term Bearish Trend",
                "explanation": f"Price is currently below the 50-day SMA, suggesting the stock might be under pressure or in a consolidation phase."
            })
        
        rsi = df_calc['RSI'].iloc[-1]
        if rsi < 40: 
            pros.append({
                "title": "Oversold Zone",
                "explanation": f"RSI is at {round(rsi, 1)}, which is near oversold levels. This often precedes a short-term price bounce or trend reversal."
            })
        elif rsi > 70: 
            cons.append({
                "title": "Highly Overbought",
                "explanation": f"RSI has surged to {round(rsi, 1)}, suggesting the stock may be overextended and due for a healthy cooling-off period."
            })
        
        if df_calc['MACD'].iloc[-1] > df_calc['Signal_Line'].iloc[-1]: 
            pros.append({
                "title": "Bullish Momentum",
                "explanation": "The MACD line is above the Signal line, confirming that short-term momentum is currently in favor of the bulls."
            })
        else: 
            cons.append({
                "title": "Bearish Momentum",
                "explanation": "The MACD has crossed below the Signal line, indicating that selling pressure is starting to outweigh buying interest."
            })

        # Fundamental Logic (Techno-Funda)
        if fundamentals:
            pe = fundamentals.get("PE Ratio")
            de = fundamentals.get("Debt to Equity")
            roe = fundamentals.get("ROE")
            
            if isinstance(pe, (int, float)):
                if pe < 25: 
                    pros.append({
                        "title": "Attractive Valuation",
                        "explanation": f"With a PE of {round(pe, 1)}, the stock is trading at a relatively lower multiple compared to high-growth peers."
                    })
                elif pe > 50: 
                    cons.append({
                        "title": "Premium Valuation",
                        "explanation": f"A PE Ratio of {round(pe, 1)} suggests the stock is priced aggressively, requiring strong future growth to justify current levels."
                    })
            
            if isinstance(de, (int, float)):
                if de < 100: 
                    pros.append({
                        "title": "Healthy Balance Sheet",
                        "explanation": f"A low Debt-to-Equity ratio ({round(de, 2)}) indicates low financial risk and strong capital structure."
                    })
                elif de > 200: 
                    cons.append({
                        "title": "High Debt Levels",
                        "explanation": f"The high Debt-to-Equity ratio ({round(de, 2)}) might increase financial vulnerability during economic downturns."
                    })
            
            if isinstance(roe, (int, float)):
                if roe > 0.15: 
                    pros.append({
                        "title": "High Profitability",
                        "explanation": f"A Return on Equity of {round(roe*100, 1)}% shows efficient management and strong profitability on capital invested."
                    })
                elif roe < 0.05: 
                    cons.append({
                        "title": "Weak ROE",
                        "explanation": f"The ROE is currently at {round(roe*100, 1)}%, which is below industry benchmarks for high-efficiency companies."
                    })
        
        # Volume/Breakout Logic
        breakout = self.detect_breakout(df)
        if breakout['status']:
            if breakout['type'] == "BULLISH BREAKOUT": 
                pros.append({
                    "title": "Institutional Breakout",
                    "explanation": f"Price has cleared key resistance on {breakout['reason']}, suggesting strong institutional buying."
                })
            else: 
                cons.append({
                    "title": "Volume Breakdown",
                    "explanation": f"The stock has broken below major support with {breakout['reason']}, which is a significant bearish signal."
                })

        vol_20 = df['Vol_SMA_20'].iloc[-1]
        if latest['Volume'] > (vol_20 * 3.0):
            pros.append({
                "title": "Whale Activity Detected",
                "explanation": f"Volume spike of {round(latest['Volume']/vol_20, 1)}x the 20-day average suggests deep-pocketed investors are entering."
            })

        # Risk Analysis Logic
        if risk_metrics:
            beta = risk_metrics.get("beta")
            if isinstance(beta, (int, float)):
                if beta < 0.8: 
                    pros.append({
                        "title": "Defensive Characteristics",
                        "explanation": f"A Beta of {beta} means the stock is less volatile than the market, providing safety during broad declines."
                    })
                elif beta > 1.5: 
                    cons.append({
                        "title": "Aggressive Volatility",
                        "explanation": f"Beta of {beta} indicates high sensitivity to market moves. Expect sharper swings than the Nifty index."
                    })
            
            corr = risk_metrics.get("correlation")
            if isinstance(corr, (int, float)) and corr < 0.3:
                pros.append({
                    "title": "Low Market Correlation",
                    "explanation": f"Correlation of {corr} suggests the stock moves independently, making it a great diversifier for your portfolio."
                })

        return {"pros": pros, "cons": cons}

    def rank_stocks_in_sector(self, sector_df, fetcher):
        """Ranks stocks within a sector based on technical health scores."""
        rankings = []
        for _, row in sector_df.iterrows():
            ticker = row['Symbol']
            df = fetcher.get_historical_data(ticker, period="1y")
            if df.empty or len(df) < 50: continue
            
            df = self.calculate_indicators(df)
            latest = df.iloc[-1]
            
            rsi_score = 100 - abs(latest['RSI'] - 50) * 2 
            trend_score = 100 if latest['Close'] > latest['SMA_50'] else 30
            momentum_score = 100 if latest['MACD'] > latest['Signal_Line'] else 0
            
            total_score = (rsi_score * 0.3) + (trend_score * 0.4) + (momentum_score * 0.3)
            
            rankings.append({
                'Symbol': ticker,
                'Company': row['Company Name'],
                'Price': round(latest['Close'], 2),
                'RSI': round(latest['RSI'], 1),
                'Score': round(total_score, 1)
            })
            
        return pd.DataFrame(rankings).sort_values(by='Score', ascending=False)

    def get_trade_advice(self, ticker, buy_price, df):
        """Generates personal advice for a specific trade position."""
        if df.empty or len(df) < 50: return "⏳ Fetching Data..."
        
        df = self.calculate_indicators(df)
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        pnl_pct = ((latest['Close'] - buy_price) / buy_price) * 100
        
        # Advice Logic
        # 1. Booking Profits (Resistance + RSI Overbought)
        if latest['RSI'] > 75:
            return "💰 PROFIT TARGET: Consider booking partial profits (RSI Overheated)."
        
        # 2. Averaging Down (At Support + Oversold)
        if latest['Close'] <= latest['SMA_50'] * 1.02 and latest['RSI'] < 40:
            if pnl_pct < -5:
                return "📉 BUY DIP: Near strong 50-day support. Good for averaging down."
            else:
                return "📈 ACCUMULATE: Strong support zone detected."

        # 3. Stop Loss / Caution (Trend Break)
        if latest['Close'] < latest['SMA_50'] and prev['Close'] >= latest['SMA_50']:
            return "🚨 CAUTION: Trend break. Set tight stop-loss!"

        # 4. Trailing Strength (Riding Momentum)
        if pnl_pct > 5 and latest['MACD'] > latest['Signal_Line']:
            return "💎 HOLD STRONG: Momentum is in your favor. Ride the trend."
            
        if pnl_pct > 0:
            return "✅ STABLE: Position is in green. Monitor RSI for exit."
        else:
            return "⏳ PATIENCE: Currently in red, but trend is intact. Hold for recovery."

    def calculate_sip_plan(self, current_age, target_goal, inflation_rate, investment_period, risk_appetite, fetcher):
        """Calculates SIP required and future value adjusted for inflation."""
        
        # 1. Inflation Adjusted Target
        # FV = PV * (1 + r)^n
        years_to_goal = investment_period
        adjusted_target = target_goal * ((1 + inflation_rate / 100) ** years_to_goal)
        
        # 2. Expected Returns based on risk appetite
        expected_returns = {
            "Conservative": 8.5,
            "Moderate": 12.0,
            "Aggressive": 16.0
        }
        annual_return = expected_returns.get(risk_appetite, 12.0)
        monthly_return = (1 + annual_return / 100) ** (1 / 12) - 1
        
        # 3. SIP Calculation
        # PMT = (FV * r) / ((1 + r)^n - 1)
        total_months = investment_period * 12
        if monthly_return > 0:
            monthly_sip = (adjusted_target * monthly_return) / (((1 + monthly_return) ** total_months) - 1)
        else:
            monthly_sip = adjusted_target / total_months
            
        # 4. Projections curve
        projections = []
        curr_val = 0
        for m in range(total_months + 1):
            projections.append(curr_val)
            curr_val = curr_val * (1 + monthly_return) + monthly_sip
            
        return {
            "monthly_sip": round(monthly_sip, 0),
            "adjusted_target": round(adjusted_target, 0),
            "expected_return": annual_return,
            "projections": projections,
            "summary": {
                "Invested Amount": round(monthly_sip * total_months, 0),
                "Estimated Returns": round(adjusted_target - (monthly_sip * total_months), 0)
            }
        }

    def get_distributed_fund_recommendations(self, risk_appetite, fetcher):
        """Provides a diversified portfolio across Equity, Debt, and Gold for resilience."""
        
        # Define categories and representative funds (Tickers/Proxies)
        categories = {
            "Large Cap":  {"Symbol": "0P0000XW7L.BO", "Name": "SBI Bluechip Fund (Large Cap)"},
            "Mid Cap":    {"Symbol": "0P0000XW91.BO", "Name": "HDFC Mid-Cap Opportunities"},
            "Small Cap":  {"Symbol": "0P0000XVW9.BO", "Name": "Nippon India Small Cap"},
            "Flexi Cap":  {"Symbol": "0P0000XW93.BO", "Name": "HDFC Flexi Cap Fund"},
            "Debt/Safe":  {"Symbol": "0P0000XVUA.BO", "Name": "SBI Liquid Fund (Debt Proxy)"},
            "Hedge/Gold": {"Symbol": "SETFGOLD.NS",  "Name": "Gold BeES (Hedge)"}
        }
        
        # Risk-based allocation percentages (Total 100%)
        allocations = {
            "Conservative": {
                "Large Cap": 30, "Mid Cap": 10, "Small Cap": 0, "Flexi Cap": 10, "Debt/Safe": 40, "Hedge/Gold": 10
            },
            "Moderate": {
                "Large Cap": 30, "Mid Cap": 20, "Small Cap": 10, "Flexi Cap": 20, "Debt/Safe": 10, "Hedge/Gold": 10
            },
            "Aggressive": {
                "Large Cap": 20, "Mid Cap": 30, "Small Cap": 20, "Flexi Cap": 20, "Debt/Safe": 0, "Hedge/Gold": 10
            }
        }
        
        selected_alloc = allocations.get(risk_appetite, allocations["Moderate"])
        recommendations = []
        
        for cat_name, weight in selected_alloc.items():
            if weight == 0: continue
            
            fund_info = categories[cat_name]
            # Fetch historical data to show resilience
            hist = fetcher.get_historical_data(fund_info['Symbol'], period="3y")
            
            if not hist.empty and len(hist) > 100:
                # Calculate CAGR
                cagr = ((hist['Close'].iloc[-1] / hist['Close'].iloc[0]) ** (1/3) - 1) * 100
                # Calculate simple volatility (standard deviation of daily returns) as a risk measure
                vol = hist['Close'].pct_change().std() * np.sqrt(252) * 100
                
                recommendations.append({
                    "Symbol": fund_info['Symbol'],
                    "Name": fund_info['Name'],
                    "Category": cat_name,
                    "Allocation": weight,
                    "CAGR_3Y": round(cagr, 2),
                    "Volatility": round(vol, 2),
                    "Role": "Resilient Buffer" if cat_name in ["Debt/Safe", "Hedge/Gold"] else ("Core Growth" if cat_name == "Large Cap" else "Alpha Generator")
                })
            else:
                # Fallback if ticker data fails
                recommendations.append({
                    "Symbol": fund_info['Symbol'],
                    "Name": fund_info['Name'],
                    "Category": cat_name,
                    "Allocation": weight,
                    "CAGR_3Y": 12.0 if "Debt" not in cat_name else 6.0,
                    "Volatility": 5.0 if "Debt" in cat_name else 20.0,
                    "Role": "Resilient Buffer" if cat_name in ["Debt/Safe", "Hedge/Gold"] else "Growth Component"
                })
                
        return recommendations
    def get_stock_seasonality(self, ticker, fetcher):
        """Analyzes 10-year historical seasonality patterns (Jan-Dec)."""
        hist = fetcher.get_historical_data(ticker, period="10y")
        if hist.empty:
            return pd.DataFrame()
            
        # Group by Year and Month
        hist['Month'] = hist.index.month
        hist['Year'] = hist.index.year
        
        # Calculate monthly returns
        monthly_data = hist.groupby(['Year', 'Month'])['Close'].last().reset_index()
        monthly_data['Return'] = monthly_data['Close'].pct_change() * 100
        
        # Drop the first row as it will have NaN return
        monthly_data = monthly_data.dropna()
        
        # Aggregate by Month
        stats = monthly_data.groupby('Month')['Return'].agg(['mean', 'std', 'count']).reset_index()
        
        # Calculate Win Rate (Positive Returns)
        win_rates = []
        for m in range(1, 13):
            m_returns = monthly_data[monthly_data['Month'] == m]['Return']
            wins = (m_returns > 0).sum()
            total = len(m_returns)
            win_rates.append(round((wins / total * 100), 1) if total > 0 else 0)
            
        stats['Win Rate %'] = win_rates
        stats['Average Return %'] = stats['mean'].round(2)
        
        # Month Names
        month_map = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun', 
                     7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'}
        stats['Month Name'] = stats['Month'].map(month_map)
        
        return stats[['Month Name', 'Average Return %', 'Win Rate %']]

    def get_ai_verdict(self, ticker, df, fundamentals=None):
        """Computes an immediate AI conviction score (1-10) and reasoning for a trade."""
        if df.empty or len(df) < 50:
            return {"score": 5, "reason": "Insufficient data for a deep verdict.", "sentiment": "Neutral"}

        df = self.calculate_indicators(df)
        latest = df.iloc[-1]
        
        score = 5 # Start neutral
        reasons = []
        
        # 1. Trend Factor (Max +2)
        sma50 = latest.get('SMA_50', 0)
        if latest['Close'] > sma50:
            score += 1
            reasons.append("Bullish Trend (Above 50 SMA)")
            if latest['Close'] > latest.get('SMA_200', 0):
                score += 1
                reasons.append("Long-term Strength (Above 200 SMA)")
        else:
            score -= 1
            reasons.append("Bearish Trend (Below 50 SMA)")
            
        # 2. Momentum Factor (Max +2)
        rsi = latest.get('RSI', 50)
        if 40 <= rsi <= 60:
            score += 1
            reasons.append("Stable RSI Zone")
        elif rsi < 35:
            score += 2
            reasons.append("Value Area (Oversold)")
        elif rsi > 70:
            score -= 2
            reasons.append("Risk Area (Overbought)")

        # 3. MACD Factor (Max +1)
        if latest.get('MACD', 0) > latest.get('Signal_Line', 0):
            score += 1
            reasons.append("Positive MACD Momentum")
        else:
            score -= 1
            reasons.append("Negative MACD Momentum")
            
        # 4. Fundamental Factor (Max +2)
        if fundamentals:
            roe = fundamentals.get('ROE', 0)
            de = fundamentals.get('Debt to Equity', 200)
            
            # Sanitize values to float
            try:
                roe_val = float(roe) if roe and str(roe) != 'N/A' else 0
                de_val = float(de) if de and str(de) != 'N/A' else 200
                
                if roe_val > 0.15 and de_val < 100:
                    score += 2
                    reasons.append("Strong Fundamentals (High ROE / Low Debt)")
                elif de_val > 300:
                    score -= 1
                    reasons.append("High Financial Leverage (Debt Risk)")
            except:
                pass

        # Clamp score between 1 and 10
        score = max(1, min(10, score))
        
        sentiment = "Neutral"
        if score >= 8: sentiment = "Very Bullish"
        elif score >= 6: sentiment = "Bullish"
        elif score <= 3: sentiment = "Bearish"
        elif score <= 4: sentiment = "Weak"
        
        return {
            "score": score,
            "sentiment": sentiment,
            "reason": " | ".join(reasons) if reasons else "Mixed technical signals."
        }