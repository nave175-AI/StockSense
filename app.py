import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from data_fetcher import DataFetcher
from analysis_engine import AnalysisEngine
from datetime import datetime
import yfinance as yf
import numpy_financial as npf

# Page Configuration
st.set_page_config(page_title="StockSense – Market Intelligence", layout="wide", page_icon="📈")

# Groww-Style Theme CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Clean white background */
    .stApp {
        background-color: #f7f9fb;
        color: #44475b;
    }

    /* Hide default sidebar decoration */
    [data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e8eaf0;
    }
    [data-testid="stSidebar"] * { color: #44475b !important; }

    /* Glassmorphism upgrade and animations */
    .glass-card {
        background: rgba(255, 255, 255, 0.7);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 20px 24px;
        border: 1px solid rgba(255, 255, 255, 0.3);
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.07);
        margin-bottom: 16px;
    }

    @keyframes pulse-signal {
        0% { box-shadow: 0 0 0 0 rgba(0, 208, 156, 0.4); }
        70% { box-shadow: 0 0 0 10px rgba(0, 208, 156, 0); }
        100% { box-shadow: 0 0 0 0 rgba(0, 208, 156, 0); }
    }

    .pulse-buy {
        animation: pulse-signal 2s infinite;
        border: 2px solid #00d09c !important;
    }

    /* Primary teal metric value */
    .metric-value {
        font-size: 22px;
        font-weight: 700;
        color: #00d09c;
    }

    /* Best pick — teal gradient */
    .best-pick-card {
        background: linear-gradient(135deg, #00d09c 0%, #00b386 100%);
        padding: 24px;
        border-radius: 12px;
        color: white;
    }

    /* Signal card */
    .signal-card {
        padding: 16px;
        border-radius: 12px;
        font-weight: 600;
        text-align: center;
        border: 1px solid #e8eaf0;
        background: #ffffff;
    }

    /* Tag chips */
    .pro-tag { background: #e6faf5; color: #00b386; padding: 4px 10px; border-radius: 20px;
               margin: 2px; display: inline-block; font-size: 0.82em; font-weight: 500; }
    .con-tag { background: #fff0f0; color: #e05c5c; padding: 4px 10px; border-radius: 20px;
               margin: 2px; display: inline-block; font-size: 0.82em; font-weight: 500; }

    /* Insight cards */
    .insight-card {
        padding: 12px 16px;
        border-radius: 10px;
        margin-bottom: 10px;
        border-left: 4px solid #e8eaf0;
    }
    .insight-pro { background: #f0fdf8; border-color: #00d09c; }
    .insight-con { background: #fff5f5; border-color: #e05c5c; }
    .insight-title { font-weight: 600; font-size: 0.92em; color: #1e293b; margin-bottom: 3px; }
    .insight-desc  { font-size: 0.83em; color: #6b7280; line-height: 1.45; }

    /* Formula box */
    .formula-box {
        background: #f7f9fb;
        padding: 10px 14px;
        border-left: 4px solid #00d09c;
        margin: 10px 0;
        font-family: monospace;
        border-radius: 0 8px 8px 0;
    }

    /* Groww-style top nav tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0px;
        border-bottom: 2px solid #e8eaf0;
        background: #ffffff;
        padding: 0 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 0;
        padding: 12px 14px;
        font-size: 0.85em;
        font-weight: 500;
        color: #6b7280;
        border-bottom: 2px solid transparent;
        margin-bottom: -2px;
    }
    .stTabs [aria-selected="true"] {
        color: #00d09c !important;
        border-bottom: 2px solid #00d09c !important;
        font-weight: 700;
    }
    .stTabs [data-baseweb="tab-panel"] {
        padding: 20px 0;
        background: transparent;
    }

    /* Primary button → Groww teal */
    .stButton > button[kind="primary"],
    button[data-testid="baseButton-primary"] {
        background-color: #00d09c !important;
        border: none !important;
        color: white !important;
        font-weight: 600;
        border-radius: 8px;
        padding: 8px 22px;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #00b386 !important;
    }

    /* Neutral/secondary buttons */
    .stButton > button {
        border-radius: 8px;
        border: 1px solid #e8eaf0;
        font-weight: 500;
    }

    /* Number inputs */
    [data-testid="stNumberInput"] input { border-radius: 8px; }

    /* Hide Streamlit default header elements */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# Initialization
fetcher = DataFetcher()
engine = AnalysisEngine()

# Data Loading (Nifty 500)
nifty_data = fetcher.get_nifty_500_data()
if nifty_data.empty:
    st.error("Failed to load Nifty 500 data. Please check your internet connection.")
    st.stop()
    
industries = fetcher.get_industry_list(nifty_data)

# Capitalisation Classification Helper
CAP_LABELS = [
    "Large Cap (≥20,000 Cr)",
    "Mid Cap (5,000–20,000 Cr)",
    "Small Cap (500–5,000 Cr)",
    "Micro Cap (<500 Cr)"
]

def get_cap_category(market_cap_cr):
    """Classifies a stock by market cap in Crore into a cap category label."""
    if market_cap_cr >= 20000:
        return "Large Cap (≥20,000 Cr)"
    elif market_cap_cr >= 5000:
        return "Mid Cap (5,000–20,000 Cr)"
    elif market_cap_cr >= 500:
        return "Small Cap (500–5,000 Cr)"
    else:
        return "Micro Cap (<500 Cr)"

# ── Groww-style Top Header Bar ─────────────────────────────────────────────
st.markdown("""
<div style="display:flex; align-items:center; padding: 10px 4px 4px 4px; margin-bottom:4px;">
    <span style="font-size:26px; font-weight:800; color:#00d09c;">StockSense</span>
    <span style="margin-left:10px; font-size:14px; color:#9ca3af; font-weight:400;">Market Intelligence Dashboard</span>
</div>
""", unsafe_allow_html=True)

# ── Global Technical Settings in sidebar (kept minimal) ────────────────────
st.sidebar.markdown("### ⚙️ Settings")
sma_window_input = st.sidebar.multiselect("SMA Windows", [10, 20, 22, 44, 50, 100, 200], default=[22, 44, 20, 50])

# ── Top Horizontal Navigation (Professional Suite) ──────────────────────
tab_labels = ["📈 Stock Analysis", "🎯 F&O Signals", "📡 Sectoral Radar", "🏛️ Strategy Vault", "🧪 Backtest Lab", "🏦 Virtual Desk", "🤖 Bot Scanner", "🏢 Industries", "🚀 Multibaggers", "💼 Portfolio", "💰 Wealth Simulator"]
TAB_SA, TAB_FO, TAB_SR, TAB_SV, TAB_BL, TAB_VD, TAB_BS, TAB_IP, TAB_MB, TAB_PA, TAB_WS = st.tabs(tab_labels)

def render_stock_analysis_ui(selected_ticker, data, sma_window_input, market_data):
    """Renders the full comprehensive stock analysis report."""
    col1, col2 = st.columns([2, 1])
    
    # Pre-calculate indicators and signals
    data = engine.calculate_indicators(data, sma_windows=sma_window_input)
    signals = engine.get_strategic_signals(data)
    fundamentals = fetcher.get_fundamental_data(selected_ticker)
    risk_metrics = engine.calculate_risk_metrics(data, market_data)
    
    with col1:
        st.markdown(f'<div class="glass-card">', unsafe_allow_html=True)
        
        # Breakout Alerts
        breakout_info = engine.detect_breakout(data)
        if breakout_info['status']:
            st.warning(f"🚀 **{breakout_info['type']} DETECTED:** {breakout_info['reason']}")

        st.subheader(f"📈 Performance & Indicators: {selected_ticker}")

        # ── 3-row subplot: Price+BB+SMAs / RSI / MACD ──────────────────────
        fig = make_subplots(
            rows=3, cols=1, shared_xaxes=True,
            vertical_spacing=0.04,
            row_heights=[0.60, 0.20, 0.20],
            subplot_titles=(None, 'RSI (14)', 'MACD (12/26/9)')
        )

        # Row 1: Candlestick
        fig.add_trace(go.Candlestick(
            x=data.index, open=data['Open'], high=data['High'],
            low=data['Low'], close=data['Close'], name="Price",
            increasing_line_color='#16a34a', decreasing_line_color='#ef4444'
        ), row=1, col=1)

        # Bollinger Bands overlay
        if 'BB_Upper' in data.columns:
            fig.add_trace(go.Scatter(
                x=data.index, y=data['BB_Upper'], name="BB Upper",
                line=dict(color='rgba(99,102,241,0.5)', width=1, dash='dot'),
                showlegend=False
            ), row=1, col=1)
            fig.add_trace(go.Scatter(
                x=data.index, y=data['BB_Lower'], name="BB Band",
                line=dict(color='rgba(99,102,241,0.5)', width=1, dash='dot'),
                fill='tonexty', fillcolor='rgba(99,102,241,0.05)', showlegend=True
            ), row=1, col=1)
            fig.add_trace(go.Scatter(
                x=data.index, y=data['BB_Middle'], name="BB Mid",
                line=dict(color='rgba(99,102,241,0.4)', width=1)
            ), row=1, col=1)

        # EMA 200 line
        if 'EMA_200' in data.columns:
            fig.add_trace(go.Scatter(
                x=data.index, y=data['EMA_200'], name="EMA 200",
                line=dict(color='#f97316', width=2)
            ), row=1, col=1)

        # VWAP line
        if 'VWAP' in data.columns:
            fig.add_trace(go.Scatter(
                x=data.index, y=data['VWAP'], name="VWAP",
                line=dict(color='#8b5cf6', width=1.5, dash='dash')
            ), row=1, col=1)

        # Entry / Exit levels
        if signals['entry'] != "N/A":
            fig.add_hline(y=signals['entry'], line_dash="dash", line_color="#16a34a",
                          annotation_text="ENTRY", row=1, col=1)
            fig.add_hline(y=signals['exit'], line_dash="dash", line_color="#dc2626",
                          annotation_text="EXIT", row=1, col=1)

        # Dynamic user-selected SMAs
        sma_colors = ['#f59e0b', '#3b82f6', '#ec4899', '#10b981', '#06b6d4']
        for i, window in enumerate(sma_window_input):
            if f'SMA_{window}' in data.columns:
                fig.add_trace(go.Scatter(
                    x=data.index, y=data[f'SMA_{window}'],
                    name=f"SMA {window}",
                    line=dict(color=sma_colors[i % len(sma_colors)], width=1.5)
                ), row=1, col=1)

        # Row 2: RSI
        if 'RSI' in data.columns:
            fig.add_trace(go.Scatter(
                x=data.index, y=data['RSI'], name="RSI",
                line=dict(color='#6366f1', width=2), showlegend=False
            ), row=2, col=1)
            fig.add_hrect(y0=70, y1=100, fillcolor='rgba(239,68,68,0.08)',
                          line_width=0, row=2, col=1)
            fig.add_hrect(y0=0, y1=30, fillcolor='rgba(22,163,74,0.08)',
                          line_width=0, row=2, col=1)
            fig.add_hline(y=70, line_dash="dot", line_color="#ef4444",
                          annotation_text="OB 70", row=2, col=1)
            fig.add_hline(y=30, line_dash="dot", line_color="#16a34a",
                          annotation_text="OS 30", row=2, col=1)

        # Row 3: MACD histogram + lines
        if 'MACD' in data.columns and 'Signal_Line' in data.columns:
            hist_vals = data['MACD_Hist'] if 'MACD_Hist' in data.columns else data['MACD'] - data['Signal_Line']
            hist_colors = ['#16a34a' if v >= 0 else '#ef4444' for v in hist_vals]
            fig.add_trace(go.Bar(
                x=data.index, y=hist_vals, name="MACD Hist",
                marker_color=hist_colors, opacity=0.6, showlegend=False
            ), row=3, col=1)
            fig.add_trace(go.Scatter(
                x=data.index, y=data['MACD'], name="MACD",
                line=dict(color='#2563eb', width=1.5), showlegend=False
            ), row=3, col=1)
            fig.add_trace(go.Scatter(
                x=data.index, y=data['Signal_Line'], name="Signal",
                line=dict(color='#f59e0b', width=1.5), showlegend=False
            ), row=3, col=1)

        fig.update_layout(
            template="plotly_white", height=750,
            xaxis_rangeslider_visible=False,
            paper_bgcolor='white', plot_bgcolor='white',
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=10, r=10, t=30, b=10)
        )
        fig.update_yaxes(title_text="RSI",  range=[0, 100], row=2, col=1)
        fig.update_yaxes(title_text="MACD", row=3, col=1)
        st.plotly_chart(fig, use_container_width=True)
        
        # ── Candlestick Pattern Detection ───────────────────────────────────
        patterns = engine.detect_candlestick_patterns(data)
        if patterns:
            pat_html = " &nbsp; ".join([
                f"<span style='background:{'#e6faf5' if p['type']=='bullish' else '#fff0f0'};color:{'#00b386' if p['type']=='bullish' else '#e05c5c'};padding:4px 10px;border-radius:20px;font-size:0.85em;font-weight:600;'>{p['emoji']} {p['pattern']}</span>"
                for p in patterns
            ])
            st.markdown(f"**📊 Pattern Detected:** {pat_html}", unsafe_allow_html=True)

        # Detailed Data Table
        with st.expander("📊 View Detailed Indicator Data"):
            st.write("Calculated values for recent trading sessions:")
            cols_to_show = [c for c in ['Open','High','Low','Close','Volume','RSI','MACD','Signal_Line','BB_Upper','BB_Lower','SMA_50','SMA_200','VWAP'] if c in data.columns]
            st.dataframe(data[cols_to_show].tail(15).style.format("{:.2f}"), use_container_width=True)
        
        # ── Seasonality Analysis (Premium Feature) ──────────────────────────
        st.markdown("---")
        st.subheader("📅 Historical Seasonality Patterns (10Y)")
        with st.spinner("Analyzing historical seasonality..."):
            seasonality_df = engine.get_stock_seasonality(selected_ticker, fetcher)
            if not seasonality_df.empty:
                # Create a heatmap-style bar chart
                import plotly.express as px
                fig_season = px.bar(
                    seasonality_df, 
                    x='Month Name', 
                    y='Average Return %',
                    color='Win Rate %',
                    text='Win Rate %',
                    color_continuous_scale='RdYlGn',
                    labels={'Win Rate %': 'Win Rate'},
                    title=f"Monthly Average Returns & Win Probability"
                )
                fig_season.update_traces(texttemplate='%{text}%', textposition='outside')
                fig_season.update_layout(height=400, template='plotly_white')
                st.plotly_chart(fig_season, use_container_width=True)
                
                # Insight box
                best_month = seasonality_df.loc[seasonality_df['Win Rate %'].idxmax()]
                if best_month['Win Rate %'] >= 70:
                    st.success(f"🌟 **Seasonal Edge:** {best_month['Month Name']} is a historically strong month for this stock with a **{best_month['Win Rate %']}%** win rate.")
            else:
                st.info("Insufficient historical data for a 10-year seasonality analysis.")

        st.markdown("---")
        st.subheader("💎 Fundamental Scorecard")
        
        if fundamentals:
            def format_val(val, fmt="{:.2f}", is_currency=True):
                if isinstance(val, (int, float)):
                    prefix = "₹" if is_currency else ""
                    if abs(val) >= 1e12: # Greater than 1 Trillion
                        return f"{prefix}{val/1e12:.3f} Trillion"
                    if abs(val) >= 1e7: # Greater than 1 Crore
                        return f"{prefix}{val/1e7:.2f} Cr"
                    return f"{prefix}{fmt.format(val)}"
                return str(val)

            # Categorized Layout
            tabs = st.tabs(["Valuation", "Profitability", "Growth", "Health & Risk"])
            
            with tabs[0]: # Valuation
                v1, v2, v3, v4 = st.columns(4)
                v1.metric("PE Ratio", format_val(fundamentals.get("PE Ratio"), is_currency=False))
                v2.metric("Forward PE", format_val(fundamentals.get("Forward PE"), is_currency=False))
                v3.metric("Price/Book", format_val(fundamentals.get("Price to Book"), is_currency=False))
                v4.metric("EV/EBITDA", format_val(fundamentals.get("EV to EBITDA"), is_currency=False))
                
                v5, v6, v7, _ = st.columns(4)
                v5.metric("Price/Sales", format_val(fundamentals.get("Price to Sales"), is_currency=False))
                v6.metric("PEG Ratio", format_val(fundamentals.get("PEG Ratio"), is_currency=False))
                
                with v7:
                    m_cap = fundamentals.get("Market Cap", "N/A")
                    formatted_mcap = format_val(m_cap) if m_cap != "N/A" else "N/A"
                    st.markdown(f"""
                        <div style="margin-top: 0px;">
                            <div style="font-size: 14px; font-weight: 400; color: #1e293b; opacity: 0.8; margin-bottom: 2px;">Market cap</div>
                            <div style="font-size: 28px; font-weight: 600; color: #1e293b;">
                                <span style="background-color: #ffffc5; padding: 2px 4px; border-radius: 4px;">{formatted_mcap}</span>
                            </div>
                        </div>
                    """, unsafe_allow_html=True)
                
            with tabs[1]: # Profitability
                p1, p2, p3, p4 = st.columns(4)
                p1.metric("Profit Margin", format_val(fundamentals.get("Profit Margin", 0)*100, "{:.2f}%", is_currency=False))
                p2.metric("Operating Margin", format_val(fundamentals.get("Operating Margin", 0)*100, "{:.2f}%", is_currency=False))
                p3.metric("EBITDA Margin", format_val(fundamentals.get("EBITDA Margin", 0)*100, "{:.2f}%", is_currency=False))
                p4.metric("ROE", format_val(fundamentals.get("ROE", 0)*100, "{:.2f}%", is_currency=False))
                st.metric("ROA", format_val(fundamentals.get("ROA", 0)*100, "{:.2f}%", is_currency=False))
                
            with tabs[2]: # Growth
                g1, g2, g3, g4 = st.columns(4)
                g1.metric("EPS (Trailing)", format_val(fundamentals.get("EPS (Trailing)")))
                g2.metric("EPS Growth (YoY)", format_val(fundamentals.get("EPS Growth (YoY)", 0)*100, "{:.2f}%", is_currency=False))
                g3.metric("Revenue Growth (YoY)", format_val(fundamentals.get("Revenue Growth (YoY)", 0)*100, "{:.2f}%", is_currency=False))
                g4.metric("Target Price", format_val(fundamentals.get("Target Price")))
                
            with tabs[3]: # Health & Risk
                h1, h2, h3, h4 = st.columns(4)
                h1.metric("Debt/Equity", format_val(fundamentals.get("Debt to Equity"), is_currency=False))
                h2.metric("Current Ratio", format_val(fundamentals.get("Current Ratio"), is_currency=False))
                h3.metric("Quick Ratio", format_val(fundamentals.get("Quick Ratio"), is_currency=False))
                h4.metric("Beta", format_val(fundamentals.get("Beta"), is_currency=False))
                st.metric("Dividend Yield", format_val(fundamentals.get("Dividend Yield", 0)*100, "{:.2f}%", is_currency=False))

        st.markdown("---")
        st.subheader("📊 Financial Statements (Figures in ₹ Crore)")
        financials = fetcher.get_financial_statements(selected_ticker)
        
        if financials:
            f_tabs = st.tabs(["Income Statement", "Balance Sheet", "Cash Flow"])
            for i, (stmt_name, periods) in enumerate(financials.items()):
                with f_tabs[i]:
                    view_type = st.radio(f"Period ({stmt_name})", ["Yearly", "Quarterly"], horizontal=True, key=f"period_{stmt_name}_{selected_ticker}")
                    df_stmt = periods[view_type]
                    if not df_stmt.empty:
                        # Scale to Crores
                        df_stmt_cr = df_stmt / 1e7
                        # Format column names to dates for cleaner header
                        df_stmt_cr.columns = [c.strftime('%b %Y') if isinstance(c, datetime) else c for c in df_stmt_cr.columns]
                        st.dataframe(df_stmt_cr.style.format("₹{:,.2f} Cr"), use_container_width=True)

                        # Visualization
                        st.write(f"📈 **{stmt_name} Trend**")
                        
                        chart_metrics = {
                            "Income Statement": ["Total Revenue", "Net Income"],
                            "Balance Sheet": ["Total Assets", "Total Liabilities Net Minority Interest"],
                            "Cash Flow": ["Operating Cash Flow", "Free Cash Flow"]
                        }
                        
                        metrics_to_plot = chart_metrics.get(stmt_name, [])
                        available_metrics = [m for m in metrics_to_plot if m in df_stmt.index]
                        
                        if available_metrics:
                            plot_df = df_stmt.loc[available_metrics].T.sort_index()
                            plot_df = plot_df / 1e7 # Scale to Cr
                            
                            fig = go.Figure()
                            for m in available_metrics:
                                fig.add_trace(go.Bar(
                                    x=plot_df.index,
                                    y=plot_df[m],
                                    name=m,
                                    text=[f"₹{val:.1f} Cr" for val in plot_df[m]],
                                    textposition='auto',
                                ))
                            
                            fig.update_layout(
                                barmode='group',
                                margin=dict(l=20, r=20, t=20, b=20),
                                height=350,
                                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                                hovermode="x unified",
                                yaxis_title="Amount (₹ Crore)"
                            )
                            st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info(f"No {view_type} data available for {stmt_name}.")
        
        # Historical Backtest Report
        with st.expander("📊 Historical Strategy Performance (Last 2 Years)"):
            st.write("Simulation of 'Buy near Support' and 'Sell near Resistance':")
            bt_results = engine.backtest_strategy(data)
            
            b1, b2, b3 = st.columns(3)
            b1.metric("Win Rate", f"{bt_results['win_rate']}%")
            b2.metric("Total Strategic ROI", f"{bt_results['total_return']}%")
            b3.metric("Trades Simulated", len(bt_results['trades']))
            
            if bt_results['trades']:
                st.write("**Last 5 Simulated Trades:**")
                st.table(pd.DataFrame(bt_results['trades']).drop(columns=['id']))
            else:
                st.info("No trades triggered in this period with current strategy parameters.")
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)

        # ── 5-Indicator Panel ───────────────────────────────────────────────
        st.subheader("📊 5 Indicator Panel")
        ind_summary = engine.get_indicator_summary(data)

        def _ind_card(label, signal, detail, color, extra=""):
            return f"""
            <div style="background:#f8fafc;border-left:4px solid {color};border-radius:8px;
                        padding:10px 14px;margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-size:0.82em;font-weight:600;color:#374151;">{label}</span>
                    <span style="background:{color};color:white;padding:2px 10px;border-radius:12px;
                                font-size:0.75em;font-weight:700;">{signal}</span>
                </div>
                <div style="font-size:0.78em;color:#6b7280;margin-top:4px;">{detail}</div>
                {f'<div style="font-size:0.76em;color:#9ca3af;margin-top:2px;">{extra}</div>' if extra else ''}
            </div>"""

        if 'sma' in ind_summary:
            s = ind_summary['sma']
            st.markdown(_ind_card(s['label'], s['status'], s['detail'], s['color'],
                                  f"SMA50 ₹{s['sma50']:,} | SMA200 ₹{s['sma200']:,}"), unsafe_allow_html=True)

        if 'rsi' in ind_summary:
            s = ind_summary['rsi']
            rsi_pct = int(s['value'])
            bar_color = s['color']
            st.markdown(_ind_card(s['label'], f"{s['signal']} | {s['value']}", s['detail'], bar_color), unsafe_allow_html=True)
            st.progress(min(rsi_pct, 100) / 100)

        if 'vwap' in ind_summary:
            s = ind_summary['vwap']
            st.markdown(_ind_card(s['label'], s['signal'], s['detail'], s['color'],
                                  f"VWAP ₹{s['value']:,} | Price ₹{s['price']:,}"), unsafe_allow_html=True)

        if 'macd' in ind_summary:
            s = ind_summary['macd']
            st.markdown(_ind_card(s['label'], s['signal'], s['status'], s['color'],
                                  f"MACD {s['macd']} | Signal {s['signal_line']} | Hist {s['histogram']}"), unsafe_allow_html=True)

        if 'bollinger' in ind_summary:
            s = ind_summary['bollinger']
            st.markdown(_ind_card(s['label'], s['signal'], s['detail'], s['color'],
                                  f"Band Width: {s['width_pct']}% | Position: {s['position']}"), unsafe_allow_html=True)

        # Combo Strategy Score for this stock
        combo = engine.calculate_combo_score(data)
        score = combo['score']
        score_color = '#16a34a' if score == 4 else '#00d09c' if score == 3 else '#f59e0b' if score == 2 else '#9ca3af'
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,{score_color}22,{score_color}11);border:1px solid {score_color}44;
                    border-radius:10px;padding:12px 16px;margin:8px 0;text-align:center;">
            <div style="font-size:0.8em;color:#6b7280;font-weight:600;">COMBO STRATEGY SCORE</div>
            <div style="font-size:2em;font-weight:800;color:{score_color};">{score}/4</div>
            <div style="font-size:0.85em;font-weight:700;color:{score_color};">{combo['signal']}</div>
            <div style="font-size:0.75em;color:#6b7280;margin-top:4px;">Entry: {combo['entry_reason']}</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("🎯 Strategic Signals")
        s = signals
        status_color = "#16a34a" if s['status'] == 'ENTRY ZONE' else "#dc2626" if s['status'] == 'EXIT ZONE' else "#1e293b"
        st.markdown(f"""
        <div class="signal-card" style="border-top: 5px solid {status_color}">
            <p style="font-size: 1.2em; color: {status_color}">{s['status']}</p>
            <div style="display: flex; justify-content: space-around; margin-top: 10px;">
                <div><p style="margin:0; font-size:0.8em; color:#64748b;">Target Entry</p><p class="metric-value">₹{s['entry']}</p></div>
                <div><p style="margin:0; font-size:0.8em; color:#64748b;">Current</p><p class="metric-value">₹{s['current']}</p></div>
                <div><p style="margin:0; font-size:0.8em; color:#64748b;">Target Exit</p><p class="metric-value">₹{s['exit']}</p></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        pc = engine.get_pros_cons(selected_ticker, data, fundamentals=fundamentals, risk_metrics=risk_metrics)
        st.markdown("<br><b>Quick Insights:</b>", unsafe_allow_html=True)
        
        if not pc['pros'] and not pc['cons']:
            st.info("No significant technical or fundamental signals detected at this time.")
        
        for p in pc['pros']:
            st.markdown(f"""
            <div class="insight-card insight-pro">
                <div class="insight-title">✅ {p['title']}</div>
                <div class="insight-desc">{p['explanation']}</div>
            </div>
            """, unsafe_allow_html=True)
            
        for c in pc['cons']:
            st.markdown(f"""
            <div class="insight-card insight-con">
                <div class="insight-title">❌ {c['title']}</div>
                <div class="insight-desc">{c['explanation']}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("💡 Analysis")
        suggestion = engine.generate_suggestions(data)
        st.info(suggestion)
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Knowledge Base / Formulas
        with st.expander("📚 Formula Reference"):
            st.markdown("Learn how we calculate these insights:")
            refs = engine.get_formula_reference()
            for name, info in refs.items():
                st.markdown(f"**{name}**")
                st.markdown(f"<div class='formula-box'>{info['Formula']}</div>", unsafe_allow_html=True)
                st.caption(f"_{info['Explanation']}_")

with TAB_SA:
    sa_col1, sa_col2, sa_col3 = st.columns(3)
    with sa_col1:
        industry_filter = st.selectbox("Filter by Industry", ["All"] + industries, key="sa_industry")
    filtered_stocks = nifty_data[nifty_data['Industry'] == industry_filter]['Symbol'].tolist() if industry_filter != "All" else nifty_data['Symbol'].tolist()
    with sa_col2:
        selected_ticker = st.selectbox("Select Stock", filtered_stocks, key="sa_ticker")
    with sa_col3:
        period = st.selectbox("Lookback Period", ["1mo", "3mo", "6mo", "1y", "3y", "5y", "10y", "max"], index=3, key="sa_period")

    market_data = fetcher.get_historical_data("^NSEI", period=period)
    data = fetcher.get_historical_data(selected_ticker, period=period)
    if not data.empty:
        render_stock_analysis_ui(selected_ticker, data, sma_window_input, market_data)
    else:
        st.error(f"No data found for {selected_ticker}. Please ensure the symbol is correct.")

# 🎯 F&O SIGNALS TAB
with TAB_FO:
    st.markdown("""
    <div style="background:linear-gradient(135deg,#00d09c22,#00b38611);border-radius:12px;
                padding:20px 24px;margin-bottom:20px;border:1px solid #00d09c33;">
        <h3 style="margin:0;color:#1e293b;">💹 F&O Trading Signals</h3>
        <p style="margin:6px 0 0;color:#6b7280;font-size:0.9em;">
            High-probability "Buy Call" and "Buy Put" signals for Indian Stocks, Crypto, and Global assets.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    asset_class = st.radio("🏢 Choose Asset Universe", ["Indian Stocks", "Cryptocurrencies", "Global Growth Stocks"], horizontal=True)
    
    if asset_class == "Indian Stocks":
        sub_category = st.selectbox("📌 Select Category", ["NSE F&O Indices", "Nifty 50 Only", "All NSE F&O Stocks (180+)", "Nifty 500 (Broad Market)"])
        # Authoritative list of F&O symbols for filtering
        fo_stocks_list = [a['Symbol'] for a in fetcher.get_all_fo_tickers()]
        
        if sub_category == "NSE F&O Indices":
            fo_universe = fetcher.get_fo_indices_tickers()
        elif sub_category == "Nifty 50 Only":
            fo_universe = fetcher.get_nifty_50_tickers()
        elif sub_category == "All NSE F&O Stocks (180+)":
            fo_universe = fetcher.get_all_fo_tickers()
        else:
            # Broad Market (Filter to only include FO-enabled stocks)
            all_nifty_500 = nifty_data[['Symbol', 'Company Name', 'Industry']].to_dict('records')
            fo_universe = [a for a in all_nifty_500 if a['Symbol'] in fo_stocks_list]
    elif asset_class == "Cryptocurrencies":
        fo_universe = fetcher.get_crypto_tickers()
    else: # Global
        fo_universe = fetcher.get_global_tickers()
        
    f_col1, f_col2 = st.columns([1, 2])
    
    with f_col1:
        st.subheader("🔍 Scanner")
        if len(fo_universe) > 5:
            scan_limit = st.slider("Assets to Scan", 5, len(fo_universe), min(50, len(fo_universe)))
        else:
            scan_limit = len(fo_universe)
            st.info(f"Scanning all {scan_limit} assets in this category.")
        if st.button(f"🚀 Scan {asset_class}", key="scan_fo_btn"):
            with st.spinner(f"Scanning {asset_class}..."):
                import random
                scan_list = random.sample(fo_universe, scan_limit)
                fo_results = []
                bar = st.progress(0)
                for i, asset in enumerate(scan_list):
                    try:
                        ticker = asset['Symbol']
                        df = fetcher.get_historical_data(ticker, period="1y")
                        if not df.empty and len(df) >= 200:
                            df = engine.calculate_indicators(df)
                            sig_res = engine.calculate_fo_signals(df)
                            if sig_res['signal'] != "WAIT / NO SIGNAL":
                                fo_results.append({
                                    "Symbol": ticker,
                                    "Company": asset['Company Name'],
                                    "Signal": sig_res['signal'],
                                    "Confidence": f"{sig_res['confidence']}%",
                                    "Score": sig_res['score']
                                })
                    except: pass
                    bar.progress((i+1)/len(scan_list))
                
                if fo_results:
                    fo_df = pd.DataFrame(fo_results).sort_values(by="Score", ascending=False)
                    st.session_state['fo_scan_results'] = fo_df
                else:
                    st.warning("No clear signals found in this scan batch. Try scanning more or check later.")

        if 'fo_scan_results' in st.session_state:
            st.write("**Top Signals Detected:**")
            st.dataframe(st.session_state['fo_scan_results'][["Symbol", "Signal", "Confidence"]], hide_index=True, use_container_width=True)
            selected_fo = st.selectbox("Select Asset for Deep Dive", st.session_state['fo_scan_results']['Symbol'].tolist())
        else:
            selected_fo = st.selectbox("Select Asset for Deep Dive", [a['Symbol'] for a in fo_universe[:20]])

    with f_col2:
        st.subheader("📊 Signal Analysis")
        deep_df = fetcher.get_historical_data(selected_fo, period="1y")
        if not deep_df.empty:
            deep_df = engine.calculate_indicators(deep_df)
            fo_sig = engine.calculate_fo_signals(deep_df)
            
            # Signal Card
            sig_color = "#16a34a" if fo_sig['signal'] == "BUY CALL" else "#dc2626" if fo_sig['signal'] == "BUY PUT" else "#6b7280"
            bg_color = "#f0fdf4" if fo_sig['signal'] == "BUY CALL" else "#fef2f2" if fo_sig['signal'] == "BUY PUT" else "#f8fafc"
            
            st.markdown(f"""
            <div style="background:{bg_color}; border: 2px solid {sig_color}; border-radius:12px; padding:24px; text-align:center;">
                <h2 style="color:{sig_color}; margin:0;">{fo_sig['signal']}</h2>
                <div style="font-size:3em; font-weight:800; color:{sig_color}; margin:10px 0;">{fo_sig['confidence']}%</div>
                <p style="color:#64748b; font-weight:600;">CONFIDENCE LEVEL</p>
                <div style="display:flex; flex-wrap:wrap; justify-content:center; gap:10px; margin-top:15px;">
                    { "".join([f'<span style="background:white; border:1px solid {sig_color}44; color:#374151; padding:4px 12px; border-radius:20px; font-size:0.85em;">{r}</span>' for r in fo_sig['reasons']]) }
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Strike Price Recommendations
            strikes = engine.get_strike_recommendations(selected_fo, deep_df['Close'].iloc[-1], fo_sig['signal'])
            if strikes:
                st.markdown("---")
                st.subheader("🎯 Recommended Strike Prices")
                s_cols = st.columns(len(strikes))
                for i, s in enumerate(strikes):
                    with s_cols[i]:
                        st.markdown(f"""
                        <div style="background:white; border:1px solid #e8eaf0; border-radius:10px; padding:15px; text-align:center;">
                            <p style="font-size:0.75em; color:#6b7280; margin:0;">{s['label']}</p>
                            <p style="font-size:1.4em; font-weight:700; color:{sig_color}; margin:5px 0;">{s['strike']}</p>
                        </div>
                        """, unsafe_allow_html=True)
            
            # Prediction insight
            if fo_sig['type'] != "Neutral":
                st.markdown(f"""
                <div style="margin-top:20px; padding:16px; background:white; border-radius:12px; border:1px solid #e8eaf0;">
                    <p style="font-weight:700; color:#1e293b; margin-bottom:8px;">🎯 Why this signal?</p>
                    <p style="font-size:0.92em; color:#4b5563; line-height:1.6;">
                        Our engine detected a <b>{fo_sig['type']}</b> structure on <b>{selected_fo}</b>. 
                        Historical patterns like <b>{fo_sig.get('pattern', 'N/A')}</b> combined with 
                        {fo_sig['reasons'][0] if fo_sig['reasons'] else 'multiple indicator alignment'} suggest a 
                        high-probability {fo_sig['signal']} opportunity.
                    </p>
                    <p style="font-size:0.8em; color:#9ca3af; font-style:italic; margin-top:10px;">
                        Note: Signals are based on technical alignment and do not account for black-swan events or news. Always use stop-loss.
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
            # Chart
            st.markdown("---")
            st.write(f"📈 **Live Chart Analysis: {selected_fo}**")
            fig_fo = go.Figure()
            fig_fo.add_trace(go.Candlestick(x=deep_df.index, open=deep_df['Open'], high=deep_df['High'], low=deep_df['Low'], close=deep_df['Close'], name="Price"))
            fig_fo.add_trace(go.Scatter(x=deep_df.index, y=deep_df['EMA_200'], name="EMA 200", line=dict(color='#f97316', width=2)))
            
            # Add signal markers on chart if possible?
            # For simplicity, just show indicators
            fig_fo.update_layout(template="plotly_white", height=450, xaxis_rangeslider_visible=True, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig_fo, use_container_width=True)

            # ⏳ Recent Signal Accuracy (Last 15 Trading Days)
            st.markdown("---")
            st.subheader("⏳ Recent Signal Accuracy (Last 15 Trading Days)")
            with st.spinner("Analyzing historical performance..."):
                perf_data = engine.get_fo_performance_comparison(deep_df, days=15)
                if perf_data:
                    perf_df = pd.DataFrame(perf_data)
                    
                    # Calculate Win Rate (excluding Neutral)
                    valid_trades = [d for d in perf_data if d['Signal'] != "WAIT / NO SIGNAL"]
                    if valid_trades:
                        wins = len([d for d in valid_trades if "Success" in d['Outcome']])
                        win_rate = (wins / len(valid_trades)) * 100
                        st.metric("15-Day Signal Accuracy", f"{win_rate:.1f}%", help="Percentage of Buy Call/Put signals that moved in the predicted direction.")
                    
                    # Display table with formatting
                    def color_outcome(val):
                        if "Success" in val: color = "#16a34a"
                        elif "Failure" in val: color = "#dc2626"
                        else: color = "#6b7280"
                        return f'color: {color}; font-weight: bold'

                    st.dataframe(
                        perf_df.style.applymap(color_outcome, subset=['Outcome']),
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("Insufficient historical data to generate a 15-day accuracy report.")
        else:
            st.error(f"Could not fetch chart data for {selected_fo}")

# 📡 SECTORAL RADAR TAB
with TAB_SR:
    st.markdown("""
    <div style="background:linear-gradient(135deg,#00d09c22,#00b38611);border-radius:12px;
                padding:20px 24px;margin-bottom:20px;border:1px solid #00d09c33;">
        <h3 style="margin:0;color:#1e293b;">📡 Sectoral Rotation Radar</h3>
        <p style="margin:6px 0 0;color:#6b7280;font-size:0.9em;">
            Identify which sectors are leading the market. Follow the money flow to stay ahead of trend reversals.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.button("🔄 Refresh Sectoral Momentum"):
        with st.spinner("Fetching sectoral data..."):
            sector_df = fetcher.get_sectoral_indices_data()
            if not sector_df.empty:
                st.session_state['sector_radar_data'] = sector_df
                
    if 'sector_radar_data' in st.session_state:
        df = st.session_state['sector_radar_data']
        
        # Rankings logic
        df = df.sort_values(by='1M %', ascending=False)
        
        m1, m2, m3 = st.columns(3)
        with m1:
            best_sector = df.iloc[0]
            st.markdown(f"""
            <div class="glass-card" style="border-top:5px solid #16a34a;">
                <p style="font-size:0.8em;color:#64748b;margin:0;">TOP PERFORMANCE (1M)</p>
                <p style="font-size:1.4em;font-weight:700;margin:4px 0;">{best_sector['Sector']}</p>
                <p style="color:#16a34a;font-weight:700;margin:0;">+{best_sector['1M %']}%</p>
            </div>
            """, unsafe_allow_html=True)
        with m2:
            heavy_hitter = df.sort_values(by='3M %', ascending=False).iloc[0]
            st.markdown(f"""
            <div class="glass-card" style="border-top:5px solid #00d09c;">
                <p style="font-size:0.8em;color:#64748b;margin:0;">L-T MOMENTUM (3M)</p>
                <p style="font-size:1.4em;font-weight:700;margin:4px 0;">{heavy_hitter['Sector']}</p>
                <p style="color:#00d09c;font-weight:700;margin:0;">+{heavy_hitter['3M %']}%</p>
            </div>
            """, unsafe_allow_html=True)
        with m3:
            laggard = df.iloc[-1]
            st.markdown(f"""
            <div class="glass-card" style="border-top:5px solid #dc2626;">
                <p style="font-size:0.8em;color:#64748b;margin:0;">UNDER PERFORMER (1M)</p>
                <p style="font-size:1.4em;font-weight:700;margin:4px 0;">{laggard['Sector']}</p>
                <p style="color:#dc2626;font-weight:700;margin:0;">{laggard['1M %']}%</p>
            </div>
            """, unsafe_allow_html=True)
            
        st.markdown("---")
        
        # Sector Heatmap
        st.subheader("📊 Sectoral Momentum Heatmap")
        import plotly.express as px
        fig_heat = px.bar(
            df, x='Sector', y='1M %', 
            color='1M %', 
            color_continuous_scale='RdYlGn',
            text='1M %',
            title="1-Month Relative Strength"
        )
        fig_heat.update_layout(height=400, template='plotly_white')
        st.plotly_chart(fig_heat, use_container_width=True)
        
        # Data table
        st.subheader("📋 Sectoral Scorecard")
        def color_trend(val):
            color = '#16a34a' if val == 'Bullish' else '#dc2626' if val == 'Bearish' else '#9ca3af'
            return f'color: {color}; font-weight: bold;'
            
        st.dataframe(
            df[['Sector', 'Price', '1M %', '3M %', 'Trend']].style
            .applymap(color_trend, subset=['Trend'])
            .background_gradient(subset=['1M %', '3M %'], cmap='RdYlGn'),
            use_container_width=True
        )
    else:
        st.info("Click 'Refresh Sectoral Momentum' to analyze current industry trends.")

with TAB_IP:
    st.subheader("🏢 Industry Comparative Analysis")
    selected_ind = st.selectbox("Select Industry", industries, key="ip_ind")
    comp_period = st.selectbox("Timeline", ["1mo", "3mo", "6mo", "1y", "3y", "5y", "10y", "max"], index=2, key="ip_period")
    
    # Capitalisation Filter
    ind_cap_choice = st.radio("🏦 Target Market Cap", ["All"] + CAP_LABELS, horizontal=True)
    
    if st.button("Generate Sector Report"):
        sector_df = nifty_data[nifty_data['Industry'] == selected_ind]
        progress_bar = st.progress(0)
        status_text = st.empty()
        rankings_list = []
        skipped = 0
        
        for i, row in enumerate(sector_df.iterrows()):
            index, data_row = row
            ticker = data_row['Symbol']
            status_text.text(f"Scanning {ticker}...")
            
            # Apply capitalisation filter (only fetch info when a specific cap is chosen)
            if ind_cap_choice != "All":
                try:
                    mc_raw = yf.Ticker(ticker).info.get('marketCap', 0) or 0
                    mc_cr = mc_raw / 1e7
                    cap_cat = get_cap_category(mc_cr)
                    if cap_cat != ind_cap_choice:
                        skipped += 1
                        progress_bar.progress((i + 1) / len(sector_df))
                        continue
                except:
                    progress_bar.progress((i + 1) / len(sector_df))
                    continue
            else:
                mc_cr = None  # Skip live lookup when "All" is selected
            
            df = fetcher.get_historical_data(ticker, period="1y")
            if not df.empty and len(df) >= 30:
                df_ind = engine.calculate_indicators(df)
                latest = df_ind.iloc[-1]
                # If mc_cr wasn't fetched yet (all-caps pass), fetch now for display
                if mc_cr is None:
                    try:
                        mc_raw = yf.Ticker(ticker).info.get('marketCap', 0) or 0
                        mc_cr = mc_raw / 1e7
                    except:
                        mc_cr = 0
                total_score = (100 - abs(latest['RSI'] - 50) * 2) * 0.3 + (100 if latest['Close'] > latest['SMA_50'] else 30) * 0.4 + (100 if latest['MACD'] > latest['Signal_Line'] else 0) * 0.3
                rankings_list.append({
                    'Symbol': ticker,
                    'Company': data_row['Company Name'],
                    'Price': round(latest['Close'], 2),
                    'Mkt Cap (Cr)': f"₹{mc_cr:,.0f}" if mc_cr else "N/A",
                    'Cap Category': get_cap_category(mc_cr) if mc_cr else "N/A",
                    'Score': round(total_score, 1)
                })
            progress_bar.progress((i + 1) / len(sector_df))
        
        rankings = pd.DataFrame(rankings_list).sort_values(by='Score', ascending=False) if rankings_list else pd.DataFrame()
        status_text.empty()
        
        if skipped > 0:
            st.info(f"ℹ️ Skipped **{skipped}** stocks that didn't match the selected capitalisation filter.")
        
        if not rankings.empty:
            best_pick = rankings.iloc[0]
            st.markdown(f"""<div class="best-pick-card"><h3>🏆 Sector Best Pick</h3><h2>{best_pick['Company']} ({best_pick['Symbol']})</h2><p>Technical Score: <b>{best_pick['Score']} / 100</b> &nbsp;|&nbsp; {best_pick.get('Cap Category', '')}: {best_pick.get('Mkt Cap (Cr)', '')}</p></div>""", unsafe_allow_html=True)
            
            st.subheader("📊 Sector Leaderboard")
            st.dataframe(rankings.style.background_gradient(subset=['Score'], cmap='RdYlGn'), use_container_width=True)
            
            st.subheader("📈 Relative Performance")
            top_5 = rankings.head(5)['Symbol'].tolist()
            comp_fig = go.Figure()
            for t in top_5:
                hist = fetcher.get_historical_data(t, period=comp_period)
                if not hist.empty:
                    normalized = (hist['Close'] / hist['Close'].iloc[0]) * 100
                    comp_fig.add_trace(go.Scatter(x=hist.index, y=normalized, name=t))
            comp_fig.update_layout(template="plotly_white", height=500, title="Growth Comparison (Base 100)", 
                                 paper_bgcolor='white', plot_bgcolor='white',
                                 yaxis_title="% of Initial Price (100 = Start)")
            st.plotly_chart(comp_fig, use_container_width=True)
        else:
            st.warning("No stocks matched the selected capitalisation filter for this sector. Try selecting more cap categories.")

with TAB_MB:
    st.subheader("🚀 Multibagger Discovery Hub")
    
    mb_universe = st.radio("🌍 Stock Universe", ["Nifty 500", "All NSE (~1,600 stocks)"], horizontal=True)
    cap_choice = st.radio("🏦 Target Market Cap", ["Penny (Under 500 Cr)", "Small (500 - 5,000 Cr)", "Mid (5,000 - 20,000 Cr)"], horizontal=True)
    cap_val = cap_choice.split(" ")[0]
    
    if mb_universe == "All NSE (~1,600 stocks)":
        st.info("⚠️ **All NSE mode:** Scanning a random sample of 100 stocks from all NSE listings. This may take 1–2 minutes.")
    
    if st.button("Identify Potential Multibaggers"):
        with st.spinner(f"Scanning market for {cap_val} cap consistent growers..."):
            if mb_universe == "All NSE (~1,600 stocks)":
                scan_source = fetcher.get_all_nse_data()
            else:
                scan_source = nifty_data
            potentials = engine.identify_high_potential_stocks(scan_source, fetcher, cap_type=cap_val)
            if not potentials.empty:
                st.success(f"Found {len(potentials)} candidates matching high-growth markers!")
                st.dataframe(potentials.style.highlight_max(axis=0, subset=['Quality Score']), use_container_width=True)
            else:
                st.warning("No matches in this sample. Higher volatility or lower growth in this segment currently.")

with TAB_PA:
    st.subheader("💼 Portfolio Management & Analysis")
    st.markdown("Upload your **Groww** (or any brokerage) CSV to analyze your holdings.")
    
    uploaded_file = st.file_uploader("Upload Portfolio CSV (Columns: Symbol/Ticker)", type=["csv"])
    
    if uploaded_file is not None:
        portfolio_df = pd.read_csv(uploaded_file)
        if not portfolio_df.empty:
            st.success(f"Successfully loaded {len(portfolio_df)} tickers.")
            
            if st.button("Analyze My Portfolio"):
                with st.spinner("Processing your holdings... This may take a minute."):
                    results = engine.analyze_portfolio(portfolio_df, fetcher)
                    summary = results['summary_df']
                    
                    if not summary.empty:
                        # Aggregate Stats Card
                        st.markdown(f"""
                        <div class="glass-card" style="background: #fdf2f2; border-left: 5px solid #ef4444;">
                            <h3>📊 Portfolio Health Summary</h3>
                            <div style="display: flex; justify-content: space-around;">
                                <div><p style="margin:0; font-size:0.8em; color:#64748b;">Stocks Analyzed</p><p class="metric-value">{results['count']}</p></div>
                                <div><p style="margin:0; font-size:0.8em; color:#64748b;">Portfolio Beta (Risk)</p><p class="metric-value">{results['avg_beta']}</p></div>
                                <div><p style="margin:0; font-size:0.8em; color:#64748b;">Action Required</p><p class="metric-value" style="color: #dc2626;">{len(summary[summary['Action'] != 'HOLD'])}</p></div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        st.subheader("🔍 Hold/Sell Recommendations")
                        
                        # Custom styling for Action column
                        def color_action(val):
                            color = 'green' if 'BUY' in val else 'red' if 'SELL' in val else 'black'
                            return f'color: {color}; font-weight: bold;'
                        
                        st.dataframe(
                            summary.style.applymap(color_action, subset=['Action'])
                            .background_gradient(subset=['Beta'], cmap='coolwarm'), 
                            use_container_width=True
                        )
                        
                        st.info("💡 **Tip:** Stocks in the 'BUY / ADD' zone are near support. Stocks in 'SELL / REDUCE' are hitting resistance or overbought.")
                        
                        # Portfolio Protection Advisor
                        st.markdown("---")
                        st.subheader("🛡️ Portfolio Protection Advisor")
                        
                        display_beta = results['avg_beta']
                        if isinstance(display_beta, (int, float)) and display_beta > 1.1:
                            st.warning(f"⚠️ **High Risk Alert:** Your Portfolio Beta is {display_beta}. This means your holdings are aggressive. If the market slides, your portfolio might decline faster than the Nifty 50.")
                            st.write("To protect your capital, consider 'Hedging' with these **Defensive Stabilizers**:")
                        else:
                            st.success(f"✅ **Balanced Risk:** Your Portfolio Beta is {display_beta}. However, adding defensive stocks can further protect you during market volatility.")
                            st.write("Recommended **Low-Volatility** stocks for your watchlist:")
                            
                        with st.spinner("Finding stabilizer stocks..."):
                            protection = engine.get_protection_recommendations(results['avg_beta'], fetcher)
                            if protection:
                                for rec in protection:
                                    st.markdown(f"""
                                    <div style="padding:15px; border-radius:10px; border:1px solid #e2e8f0; margin-bottom:10px; background:white;">
                                        <h4 style="margin:0; color:#1e293b;">🛡️ {rec['Symbol']}</h4>
                                        <p style="margin:5px 0; color:#475569; font-size:0.9em;"><b>Beta:</b> {rec['Beta']} | <b>RSI:</b> {rec['RSI']}</p>
                                        <p style="margin:0; color:#1e293b; font-size:0.95em;">{rec['Reason']}</p>
                                    </div>
                                    """, unsafe_allow_html=True)
                            else:
                                st.info("Current market levels suggest your current diversification is sufficient.")
                    else:
                        st.error("Could not find data for the symbols in your file. Please ensure symbols are in 'Symbol' or 'Ticker' column (e.g., RELIANCE or RELIANCE.NS).")
        else:
            st.error("Uploaded CSV is empty.")
    else:
        # Example Template Info
        st.info("📂 **Upload format:** Your file should have a column named **'Symbol'** or **'Ticker'**. E.g., RELIANCE.NS, TCS, INFY.BO")

with TAB_BS:
    st.subheader("🤖 Smart Bot Market Scanner (24/7 Signals)")
    
    # Universe Selector
    bot_universe = st.radio("🌍 Stock Universe", ["Nifty 500", "All NSE (~1,600 stocks)"], horizontal=True,
                            help="All NSE covers every EQ-series listed stock. Scans a 200-stock sample for speed.")
    
    if bot_universe == "All NSE (~1,600 stocks)":
        st.markdown("Automated high-probability signal detection across the **entire NSE** universe.")
        st.warning("⏱️ **All NSE Mode:** The scanner samples up to **200 stocks** from all NSE listings using 10 parallel threads. Estimated time: 3–5 minutes.")
        # Load all NSE data on demand (cached in session state for performance)
        if 'all_nse_data' not in st.session_state:
            with st.spinner("📡 Loading full NSE equity listing..."):
                st.session_state['all_nse_data'] = fetcher.get_all_nse_data()
        bot_base_data = st.session_state['all_nse_data']
        # Sector filter for All NSE — uses yfinance sector info during pre-filter pass
        bot_sector_filter = st.selectbox(
            "🎯 Target Sector (All NSE)",
            ["All Sectors"] + industries,
            help="Sector is fetched live from yfinance during pre-filtering. Adds ~1-2 min to scan time."
        )
        if bot_sector_filter != "All Sectors":
            st.caption(f"ℹ️ Sector '{bot_sector_filter}' will be matched against yfinance sector/industry data during the pre-filter pass.")
    else:
        st.markdown("Automated high-probability signal detection across the **Nifty 500** universe.")
        bot_base_data = nifty_data
        # Industry Filter for Bot Scan (Nifty 500 has pre-loaded industry data)
        bot_sector_filter = st.selectbox("🎯 Target Sector for Bot Radar", ["All Nifty 500"] + industries)
    
    st.info("💡 **Bot Logic:** This scanner identifies 'Critical Buy' signals by looking for early-stage bullish momentum (MACD Crossovers) combined with oversold RSI levels.")
    
    # Capitalisation Filter for Bot Scan
    bot_cap_choice = st.radio("🏦 Target Market Cap", ["All Caps"] + CAP_LABELS, horizontal=True)
    
    # Decision Intelligence Matrix
    with st.expander("🧠 Decision Intelligence Guide: How to interpret RSI & 24h Change"):
        st.markdown("""
        Use this matrix to understand the **quality** of the signal. Combining price speed (24h Change) and momentum (RSI) gives you a professional advantage.
        """)
        
        # Decision Matrix Data
        decision_data = {
            "RSI Level": ["Below 40", "Below 40", "40 to 60", "40 to 60", "Above 70", "Above 75", "Any Level"],
            "24h Change": ["⚪ Flat (0-1%)", "🟢 Positive (+2%+)", "🟢 Positive", "🔴 Negative", "🟢 Positive", "🔴 Negative", "🔴 Heavy Fall (-4%+)"],
            "Market Phase": ["Golden Accumulation", "Recovery Spark", "Trending Uptrend", "Healthy Pullback", "Overheated Climax", "Exhaustion", "Trend Reversal"],
            "Recommended Action": ["✅ BUY (Early)", "🚀 STRONG BUY", "📈 HOLD / ADD", "⏳ WAIT / BUY DIP", "💰 SELL (Book Profit)", "🚨 EXIT IMMEDIATELY", "⚠️ STOP LOSS (EXIT)"]
        }
        df_decision = pd.DataFrame(decision_data)
        
        # Display as a styled table
        st.table(df_decision)
        
        st.info("💡 **Pro-Tip:** The best 'Hidden Gems' usually have **RSI < 40** and **24h Change < 1%**. This means you are buying before the crowd even notices the move!")

    # --- Two-Step Scan UX ---
    # Build a signature from the current filter selections.
    # If ANY filter changes, the prepared list is invalidated automatically.
    filter_signature = (bot_universe, bot_sector_filter, bot_cap_choice)
    if st.session_state.get('bot_filter_signature') != filter_signature:
        # Filters changed — clear the prepared list
        st.session_state.pop('bot_prepared_data', None)
        st.session_state['bot_filter_ready'] = False

    # Determine whether a live yfinance pre-filter pass is actually needed
    needs_yf_pass = (bot_cap_choice != "All Caps") or (
        bot_universe == "All NSE (~1,600 stocks)" and bot_sector_filter != "All Sectors"
    )

    st.markdown("---")

    if not needs_yf_pass:
        # No slow filter needed — Nifty 500 industry filter is instant.
        # Mark as ready immediately so the scan button is always green.
        scan_data = bot_base_data
        if bot_universe == "Nifty 500" and bot_sector_filter != "All Nifty 500":
            scan_data = bot_base_data[bot_base_data['Industry'] == bot_sector_filter]
        st.session_state['bot_prepared_data'] = scan_data
        st.session_state['bot_filter_ready'] = True
        st.session_state['bot_filter_signature'] = filter_signature

    else:
        # Step 1 — Prepare Scan List button (runs the slow yfinance pass)
        if not st.session_state.get('bot_filter_ready'):
            filter_desc_parts = []
            if bot_sector_filter not in ("All Sectors", "All Nifty 500"):
                filter_desc_parts.append(f"Sector: **{bot_sector_filter}**")
            if bot_cap_choice != "All Caps":
                filter_desc_parts.append(f"Cap: **{bot_cap_choice}**")
            filter_summary = " + ".join(filter_desc_parts) if filter_desc_parts else "your filters"
            st.info(f"🔧 Filters selected — {filter_summary}. Click **Prepare Scan List** to pre-filter stocks in the background before scanning.")

            if st.button("🔧 Prepare Scan List", help="Runs the yfinance sector & cap pre-filter. Once done, the Start Scan button turns green."):
                scan_data = bot_base_data
                if bot_universe == "Nifty 500" and bot_sector_filter != "All Nifty 500":
                    scan_data = bot_base_data[bot_base_data['Industry'] == bot_sector_filter]

                filter_label = " + ".join(filter(None, [
                    bot_sector_filter if bot_sector_filter not in ("All Sectors", "All Nifty 500") else "",
                    bot_cap_choice if bot_cap_choice != "All Caps" else ""
                ])) or "filters"

                progress_placeholder = st.empty()
                count_done = 0
                filtered_rows = []

                progress_placeholder.info(f"⏳ Pre-filtering {len(scan_data)} stocks for {filter_label}... (0 / {len(scan_data)} done)")

                for idx, (_, r) in enumerate(scan_data.iterrows()):
                    try:
                        info = yf.Ticker(r['Symbol']).info
                        # Cap check
                        if bot_cap_choice != "All Caps":
                            mc_raw = info.get('marketCap', 0) or 0
                            if get_cap_category(mc_raw / 1e7) != bot_cap_choice:
                                continue
                        # Sector check (All NSE mode only)
                        if bot_universe == "All NSE (~1,600 stocks)" and bot_sector_filter != "All Sectors":
                            yf_sector = info.get('sector', '') or ''
                            yf_industry = info.get('industryDisp', info.get('industry', '')) or ''
                            chosen = bot_sector_filter.lower()
                            if chosen not in yf_sector.lower() and chosen not in yf_industry.lower():
                                continue
                        filtered_rows.append(r)
                    except:
                        pass
                    count_done += 1
                    if count_done % 10 == 0 or count_done == len(scan_data):
                        progress_placeholder.info(f"⏳ Pre-filtering {len(scan_data)} stocks for {filter_label}... ({count_done} / {len(scan_data)} checked, {len(filtered_rows)} matched so far)")

                prepared = pd.DataFrame(filtered_rows, columns=scan_data.columns) if filtered_rows else pd.DataFrame(columns=scan_data.columns)
                st.session_state['bot_prepared_data'] = prepared
                st.session_state['bot_filter_ready'] = True
                st.session_state['bot_filter_signature'] = filter_signature
                progress_placeholder.empty()
                st.rerun()

    # Step 2 — Start Market Scan (green, only available after preparing)
    if st.session_state.get('bot_filter_ready'):
        prepared = st.session_state.get('bot_prepared_data', pd.DataFrame())
        n_ready = len(prepared)
        st.success(f"✅ **{n_ready} stocks ready to scan.** Press the button below to start signal detection.")

        if st.button("🚀 Start Market Scan", type="primary", disabled=(n_ready == 0)):
            sector_label = bot_sector_filter if bot_sector_filter not in ("All Nifty 500", "All Sectors") else "all"
            with st.spinner(f"🤖 Bot is scanning {n_ready} {sector_label} stocks for moving trends..."):
                signals_df = engine.run_market_scan(prepared, fetcher)
                st.session_state['bot_signals'] = signals_df
                st.session_state['scan_completed'] = True


    if st.session_state.get('scan_completed'):
        signals_df = st.session_state.get('bot_signals', pd.DataFrame())
        
        if not signals_df.empty:
            st.success(f"Successfully identified {len(signals_df)} high-conviction signals!")
            
            # Signal Categorization Metrics
            m1, m2, m3 = st.columns(3)
            m1.metric("Critical Buys (High Prob)", len(signals_df[signals_df['Signal'] == 'CRITICAL BUY']))
            m2.metric("Strong Buys", len(signals_df[signals_df['Signal'] == 'STRONG BUY']))
            m3.metric("Urgent Sells", len(signals_df[signals_df['Signal'] == 'URGENT SELL']))
            
            # Custom Styling for Signal Table
            def color_signal(val):
                if val == 'CRITICAL BUY': return 'background-color: #dcfce7; color: #166534; font-weight: bold;'
                if val == 'STRONG BUY': return 'background-color: #f0f9ff; color: #0369a1;'
                if val == 'URGENT SELL': return 'background-color: #fef2f2; color: #991b1b; font-weight: bold;'
                return ''
            
            def color_hold(val):
                return 'color: #64748b; font-style: italic;'
            
            st.dataframe(
                signals_df.style.applymap(color_signal, subset=['Signal']).applymap(color_hold, subset=['Hold Period']),
                use_container_width=True
            )

            # Deep Dive Selection
            st.markdown("---")
            st.subheader("🔍 Comprehensive Analysis Engine")
            st.write("Select a stock below to trigger the **Full Analysis Suite** (Charts, Fundamentals, Backtests) without leaving this tab.")
            
            # Use st.pills for a more direct selection experience (available in Streamlit 1.54.0)
            selected_for_dive = st.pills(
                "Select Stock for Full Insight", 
                ["None"] + signals_df['Symbol'].tolist(),
                selection_mode="single",
                default="None"
            )
            
            if selected_for_dive and selected_for_dive != "None":
                # Timeline Selector for Bot Deep-Dive
                st.markdown("---")
                c_head, c_sel = st.columns([2, 1])
                with c_head:
                    st.write(f"### 🧪 behavior Analysis: {selected_for_dive}")
                with c_sel:
                    bot_period = st.selectbox("Select behavior Timeline", ["1mo", "3mo", "6mo", "1y", "3y", "5y", "10y", "max"], index=3)
                
                with st.spinner(f"Running full intelligence suite for {selected_for_dive}..."):
                    # Fetch required data for the analysis using selected period
                    dive_data = fetcher.get_historical_data(selected_for_dive, period=bot_period)
                    # Market data is needed for risk/beta calculations
                    market_bench = fetcher.get_historical_data("^NSEI", period=bot_period)
                    
                    if not dive_data.empty:
                        # Render the EXACT SAME UI as the Stock Analysis tab
                        render_stock_analysis_ui(selected_for_dive, dive_data, sma_window_input, market_bench)
                    else:
                        st.error(f"Could not fetch historical data for {selected_for_dive}.")
        else:
            st.info("Market scan complete. No high-conviction signals found at this exact moment. Try again in 15 minutes.")

# Note: TAB_TT was upgraded to TAB_VD (Virtual Desk) in the Professional Suite update.

with TAB_WS:
    st.markdown("""
    <div class="glass-card" style="border-left:4px solid #00d09c; padding:20px; border-radius:12px; border:1px solid #e8eaf0; background:white; margin-bottom:20px;">
        <h3 style="margin:0; color:#1e293b;">💰 Smart SIP & Wealth Planner</h3>
        <p style="color:#6b7280; margin-top:5px;">Calculate the exact monthly investment needed to reach your dreams, adjusted for inflation.</p>
    </div>
    """, unsafe_allow_html=True)
    
    with st.container():
        c1, c2 = st.columns(2)
        with c1:
            curr_age = st.number_input("👤 Current Age", min_value=1, max_value=100, value=25, key="ws_age")
            target_goal = st.number_input("🎯 Target Goal (Current Value in ₹)", min_value=100000, value=10000000, step=500000, key="ws_goal")
        with c2:
            inflation = st.slider("📈 Expected Inflation (%)", 1, 15, 6, key="ws_inflation")
            years = st.number_input("⏳ Investment Period (Years)", min_value=1, max_value=50, value=15, key="ws_years")
            
        w_risk = st.pills("Risk Appetite", ["Conservative", "Moderate", "Aggressive"], default="Moderate", key="ws_risk")
        
    if st.button("🚀 Calculate Monthly SIP", type="primary"):
        plan = engine.calculate_sip_plan(curr_age, target_goal, inflation, years, w_risk, fetcher)
        st.session_state['sip_plan'] = plan
        st.session_state['sip_calculated'] = True

    if st.session_state.get('sip_calculated'):
        plan = st.session_state['sip_plan']
        
        st.markdown("---")
        
        # --- High Level Result ---
        res_c1, res_c2, res_c3 = st.columns(3)
        res_c1.metric("Monthly SIP Needed", f"₹{plan['monthly_sip']:,.0f}")
        res_c2.metric("Inflation Adjusted Goal", f"₹{plan['adjusted_target']:,.0f}")
        res_c3.metric("Expected Return (p.a.)", f"{plan['expected_return']}%")

        # --- Wealth Accumulation Chart ---
        st.subheader("📈 Projected Wealth Accumulation")
        proj_df = pd.DataFrame({
            "Month": range(len(plan['projections'])),
            "Estimated Wealth": plan['projections']
        }).set_index("Month")
        st.area_chart(proj_df, color="#00d09c")
        
        st.info(f"💡 Based on your **{w_risk}** risk profile, we've assumed a **{plan['expected_return']}%** annual return. Your target of ₹{target_goal:,.0f} today will be worth approximately ₹{plan['adjusted_target']:,.0f} in {years} years due to inflation.")

        st.markdown("---")
        
        # --- Mutual Fund Recommendations Logic ---
        show_funds = st.toggle("📂 Click to see which exact mutual funds to invest", key="show_funds_toggle")
        
        if show_funds:
            with st.spinner("🔍 Fetching historical performance of recommended funds..."):
                mf_recommendations = engine.get_distributed_fund_recommendations(w_risk, fetcher)
                
                st.subheader("🏦 Distributed Mutual Fund Portfolio")
                st.write(f"This portfolio is distributed across **{len(mf_recommendations)} categories** to ensure that if one sector underperforms, others can compensate.")
                
                # --- Asset Allocation Pie Chart ---
                import plotly.express as px
                alloc_data = pd.DataFrame(mf_recommendations)
                fig = px.pie(alloc_data, values='Allocation', names='Category', 
                             title="Target Asset Allocation",
                             color_discrete_sequence=px.colors.sequential.Teal_r)
                fig.update_layout(showlegend=True, margin=dict(t=30, b=0, l=0, r=0), height=300)
                
                c1, c2 = st.columns([1, 1.5])
                with c1:
                    st.plotly_chart(fig, use_container_width=True)
                with c2:
                    st.markdown("""
                    <div style="background:#f0fdfa; padding:15px; border-radius:10px; border:1px solid #5eead4; margin-top:20px;">
                        <h4 style="color:#0f766e; margin-top:0;">🛡️ Resilience Strategy</h4>
                        <p style="font-size:0.9em; color:#134e4a;">
                            We've distributed your <b>₹{plan['monthly_sip']:,.0f}</b> SIP across multiple asset classes:
                            <ul style="padding-left:18px;">
                                <li><b>Core Growth:</b> Large & Flexi Cap for stable equity exposure.</li>
                                <li><b>Alpha Boost:</b> Mid & Small Cap for high-performance cycles.</li>
                                <li><b>Shock Absorbers:</b> Debt & Gold to protect capital during market crashes.</li>
                            </ul>
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Display individual fund cards grouped by category
                st.markdown("### 📋 Exact Investment Distribution")
                
                # Group funds into rows of 3
                for i in range(0, len(mf_recommendations), 3):
                    cols = st.columns(3)
                    for j, fund in enumerate(mf_recommendations[i:i+3]):
                        fund_amt = (plan['monthly_sip'] * fund['Allocation']) / 100
                        with cols[j]:
                            st.markdown(f"""
                            <div class="glass-card" style="border-top: 4px solid #00d09c; height: 100%; padding:15px; background:white; border:1px solid #e2e8f0; border-radius:10px;">
                                <p style="font-size: 0.75em; color: #64748b; font-weight: 700; margin-bottom: 2px; text-transform: uppercase;">{fund['Category']}</p>
                                <h4 style="margin: 0; color: #1e293b; font-size:1em;">{fund['Name']}</h4>
                                <p style="margin: 10px 0; color: #00d09c; font-size: 1.5em; font-weight: 800;">₹{fund_amt:,.0f}</p>
                                <div style="display:flex; justify-content:space-between; align-items:center;">
                                    <span style="font-size: 0.8em; color: #44475b;">Allocated: <b>{fund['Allocation']}%</b></span>
                                    <span style="background: #e6faf5; color: #00b386; font-size: 0.7em; padding: 2px 6px; border-radius: 4px; font-weight:bold;">{fund['Role']}</span>
                                </div>
                                <div style="border-top:1px solid #f1f5f9; margin-top:12px; padding-top:10px;">
                                    <p style="font-size: 0.75em; color: #64748b; margin: 0;"><b>3Y CAGR:</b> {fund['CAGR_3Y']}% | <b>Risk (Vol):</b> {fund['Volatility']}%</p>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                
                st.caption("⚠️ Disclamer: Asset allocation depends on your risk profile. Past performance of proxies (Stocks/ETFs) used for these funds is not a guarantee of future returns.")


# ═══════════════════════════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════
# 🏛️ STRATEGY VAULT — Advanced Multi-Strategy Scanner
# ═══════════════════════════════════════════════════════════════════════════
with TAB_SV:
    st.markdown("""
    <div style="background:linear-gradient(135deg,#6366f122,#3b82f611);border-radius:12px;
                padding:20px 24px;margin-bottom:20px;border:1px solid #6366f133;">
        <h3 style="margin:0;color:#1e293b;">🏛️ Strategy Vault</h3>
        <p style="margin:6px 0 0;color:#6b7280;font-size:0.9em;">
            Access professional algorithmic strategies. Select a strategy from the vault to scan the market for high-conviction entries.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # ── Strategy Selection ──────────────────────────────────────────────────
    vault_cols = st.columns(3)
    with vault_cols[0]:
        st.markdown("""
        <div class="glass-card" style="padding:15px;border-left:4px solid #00d09c;">
            <h4 style="margin:0;">🎯 Combo Strategy</h4>
            <p style="font-size:0.8em;color:#6b7280;">Trend + Momentum + MACD + Volume. High probability swing entries.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Select Combo Strategy", use_container_width=True, key="sel_combo"):
            st.session_state['selected_strategy'] = "Combo Strategy"
            
    with vault_cols[1]:
        st.markdown("""
        <div class="glass-card" style="padding:15px;border-left:4px solid #6366f1;">
            <h4 style="margin:0;">📉 Mean Reversion</h4>
            <p style="font-size:0.8em;color:#6b7280;">Bollinger Bands + RSI. Targets overextended stocks for a snap-back move.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Select Mean Reversion", use_container_width=True, key="sel_mr"):
            st.session_state['selected_strategy'] = "Mean Reversion"

    with vault_cols[2]:
        st.markdown("""
        <div class="glass-card" style="padding:15px;border-left:4px solid #f59e0b;">
            <h4 style="margin:0;">🚀 Momentum Scalper</h4>
            <p style="font-size:0.8em;color:#6b7280;">Fast trend following. Captures strong volume-backed price surges.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Select Momentum Scalper", use_container_width=True, key="sel_ms"):
            st.session_state['selected_strategy'] = "Momentum Scalper"

    current_strat = st.session_state.get('selected_strategy', "Combo Strategy")
    st.info(f"📍 **Currently Active:** {current_strat}")

    # ── Combo Strategy Legend ──────────────────────────────────────────────
    with st.expander("📚 How the Combo Score Works"):
        leg_c1, leg_c2, leg_c3, leg_c4 = st.columns(4)
        leg_c1.markdown("""
        **Score 4/4 — STRONG BUY** 🟢  
        All 4 conditions met simultaneously.  
        Highest probability entry — professional grade signal.
        """)
        leg_c2.markdown("""
        **Score 3/4 — HIGH PROB BUY** 🔵  
        3 of 4 conditions met.  
        High probability but one confirmation missing.
        """)
        leg_c3.markdown("""
        **Score 2/4 — WATCH** 🟡  
        2 conditions met.  
        Stock setting up. Monitor closely for full alignment.
        """)
        leg_c4.markdown("""
        **Exit Conditions:**  
        • RSI > 70 (overbought)  
        • MACD bearish crossover  
        • Price breaks below EMA 20
        """)

    st.markdown("---")

    # ── Scan Controls ──────────────────────────────────────────────────────
    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns(4)
    with ctrl1:
        sg_universe = st.radio(
            "📡 Stock Universe",
            ["Nifty 500", "All NSE (~1,600 stocks)"],
            horizontal=True,
            key="sg_universe"
        )
    # Universe change detection for filter reset
    if "prev_sg_universe" not in st.session_state:
        st.session_state["prev_sg_universe"] = sg_universe
    
    if st.session_state["prev_sg_universe"] != sg_universe:
        st.session_state["sg_industry"] = "All"
        st.session_state["prev_sg_universe"] = sg_universe
        st.rerun()

    with ctrl2:
        sg_industry = st.selectbox(
            "🏢 Industry Filter",
            options=["All", "Unknown"] + industries,
            index=0,
            key="sg_industry"
        )
    with ctrl3:
        sg_min_score = st.selectbox(
            "🎯 Min Combo Score",
            options=[2, 3, 4],
            index=0,
            format_func=lambda x: f"{x}/4 {'+' if x<4 else ''}",
            key="sg_min_score"
        )
    with ctrl4:
        sg_sample = st.slider(
            "📊 Sample Size",
            min_value=50, max_value=300, value=150, step=50,
            key="sg_sample"
        )

    if sg_universe == "All NSE (~1,600 stocks)":
        st.info("⏱️ **All NSE Mode:** The scanner samples from all NSE listings using 10 parallel threads. Estimated time: 3–5 minutes.")
        if 'all_nse_data' not in st.session_state:
            with st.spinner("📡 Loading full NSE equity listing..."):
                st.session_state['all_nse_data'] = fetcher.get_all_nse_data(nifty_data=nifty_data)
        sg_base_data = st.session_state['all_nse_data']
    else:
        sg_base_data = nifty_data

    scan_col, _ = st.columns([1, 3])
    with scan_col:
        run_vault_scan = st.button(f"🚀 Run {current_strat} Scan", type="primary", key="sg_run_scan")

    if run_vault_scan:
        with st.spinner(f"🤖 Scanning {sg_sample} stocks across {sg_universe} for {current_strat} signals..."):
            vault_results = engine.run_strategy_scan(sg_base_data, fetcher, strategy_name=current_strat, sample_size=sg_sample, industry=sg_industry)
            st.session_state['vault_results'] = vault_results
            st.session_state['vault_scan_done'] = True

    if st.session_state.get('vault_scan_done') and 'vault_results' in st.session_state:
        vault_df = st.session_state['vault_results']

        if vault_df.empty:
            st.warning(f"No stocks found meeting the {current_strat} criteria in this scan sample. Try increasing the sample size or lowering requirements.")
        else:
            # ── Summary metrics ────────────────────────────────────────────
            m1, m2, m3 = st.columns(3)
            m1.metric("Stocks Scanned", sg_sample)
            m2.metric("Signals Found", len(vault_df))
            m3.metric("Highest Score", int(vault_df['Score'].max()))

            st.markdown("---")
            st.subheader(f"📊 {current_strat} Signals")

            # ── Styling ────────────────────────────────────────────────────
            def style_signal(val):
                if val == "STRONG BUY":
                    return 'background-color:#dcfce7;color:#166534;font-weight:700;'
                if val == "HIGH PROB BUY":
                    return 'background-color:#dbeafe;color:#1e40af;font-weight:700;'
                if val == "WATCH":
                    return 'background-color:#fef9c3;color:#854d0e;font-weight:600;'
                return ''

            # Logic to apply pulse animation to the display (handled via markdown injection or table styling)
            # For simplicity, we apply it to the Signal category in dataframes via display logic
            
            def style_score(val):
                if val == 4: return 'background-color:#dcfce7;color:#166534;font-weight:800;text-align:center;'
                if val == 3: return 'background-color:#dbeafe;color:#1e40af;font-weight:700;text-align:center;'
                if val == 2: return 'background-color:#fef9c3;color:#854d0e;font-weight:600;text-align:center;'
                return ''

            def style_chg(val):
                try:
                    v = float(val)
                    return f'color:{"#16a34a" if v >= 0 else "#dc2626"};font-weight:600;'
                except:
                    return ''

            display_cols = ['Symbol', 'Company', 'Score', 'Signal', 'Price', '24h Chg %',
                            'RSI', 'Trend', 'Pattern']
            available_cols = [c for c in display_cols if c in vault_df.columns]

            styled_df = (
                vault_df[available_cols]
                .style
                .applymap(style_signal, subset=['Signal'])
                .applymap(style_score,  subset=['Score'])
                .applymap(style_chg,    subset=['24h Chg %'])
                .format({'Price': '₹{:.2f}', '24h Chg %': '{:+.2f}%', 'RSI': '{:.1f}'})
            )
            st.dataframe(styled_df, use_container_width=True, height=400)

            # --- Export Results ---
            csv = vault_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📩 Download Results as CSV",
                data=csv,
                file_name=f"vault_signals_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime='text/csv',
            )

            # Entry/Exit conditions table
            with st.expander("📋 View Entry & Exit Conditions"):
                cond_cols = ['Symbol', 'Signal', 'Entry', 'Exit Watch']
                cond_available = [c for c in cond_cols if c in vault_df.columns]
                st.dataframe(vault_df[cond_available], use_container_width=True)

            st.markdown("---")

            # ── Deep Dive ─────────────────────────────────────────────────
            st.subheader("🔍 Deep Dive Analysis")
            st.write("Select a stock from the scan results to run the full Analysis Suite.")

            dive_options = ["None"] + vault_df['Symbol'].tolist()
            sg_selected = st.pills(
                "Select Stock for Deep Dive",
                dive_options,
                selection_mode="single",
                default="None",
                key="sg_dive"
            )

            if sg_selected and sg_selected != "None":
                st.markdown("---")
                sg_period = st.selectbox(
                    "Select Chart Timeline",
                    ["1mo", "3mo", "6mo", "1y", "3y", "5y"],
                    index=3,
                    key="sg_dive_period"
                )
                with st.spinner(f"Running full analysis for {sg_selected}..."):
                    sg_dive_data   = fetcher.get_historical_data(sg_selected, period=sg_period)
                    sg_market_data = fetcher.get_historical_data("^NSEI",     period=sg_period)
                    if not sg_dive_data.empty:
                        render_stock_analysis_ui(sg_selected, sg_dive_data, sma_window_input, sg_market_data)
                    else:
                        st.error(f"Could not fetch data for {sg_selected}.")

# 🧪 BACKTEST LAB TAB
with TAB_BL:
    st.markdown("""
    <div class="glass-card" style="border-left:4px solid #6366f1;">
        <h3 style="margin:0;">🧪 Backtest Lab</h3>
        <p style="color:#6b7280;">Simulate strategies on historical data to verify win rates and risk metrics.</p>
    </div>
    """, unsafe_allow_html=True)
    
    b1, b2, b3 = st.columns([2, 1, 1])
    with b1:
        bt_ticker = st.selectbox("Select Stock/Index", nifty_data['Symbol'].tolist() + ["^NSEI"], key="bt_ticker")
    with b2:
        bt_strat = st.selectbox("Strategy", ["Combo Strategy", "Mean Reversion", "Momentum Scalper"], key="bt_strat")
    with b3:
        bt_period = st.selectbox("Historical Lookback", ["1y", "2y", "5y"], index=0, key="bt_period")
        
    if st.button("🔬 Run Backtest Simulation", type="primary"):
        with st.spinner(f"Simulating {bt_strat} on {bt_ticker}..."):
            bt_data = fetcher.get_historical_data(bt_ticker, period=bt_period)
            if not bt_data.empty:
                bt_data = engine.calculate_indicators(bt_data)
                # Note: Currently using the built-in generic backtest in AnalysisEngine. 
                # In a real app, we'd have dedicated backtesters per strategy.
                results = engine.backtest_strategy(bt_data)
                
                # Extended Metrics
                m_df = pd.DataFrame(results['trades'])
                metrics = engine.calculate_performance_metrics(m_df)
                
                # UI Layout
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Win Rate", f"{results['win_rate']}%")
                col2.metric("Total Return", f"{results['total_return']}%")
                col3.metric("Max Drawdown", f"{metrics.get('Max Drawdown %', 'N/A')}%")
                col4.metric("Sharpe Ratio", metrics.get('Sharpe Ratio', 'N/A'))
                
                st.markdown("---")
                st.subheader("📜 Recent Trade Simulation Log")
                st.dataframe(pd.DataFrame(results['trades']), use_container_width=True)
                
                # Equity Curve Mockup (Visual placeholder for premium look)
                st.info("💡 Equity Curve visualization coming soon in next update.")
            else:
                st.error("Could not fetch data for backtesting.")

# 🏦 VIRTUAL DESK TAB (Upgraded Trade Tracker)
with TAB_VD:
    st.markdown("""
    <div class="glass-card" style="border-left:4px solid #10b981;">
        <h3 style="margin:0;">🏦 Virtual Desk</h3>
        <p style="color:#6b7280;">Paper trading environment. Test your conviction without risking real capital.</p>
    </div>
    """, unsafe_allow_html=True)

    # Initialize Session State for Virtual Trades
    if 'virtual_trades' not in st.session_state:
        st.session_state['virtual_trades'] = []

    # Trade Input
    with st.expander("➕ Place Virtual Order", expanded=True):
        c1, c2, c3 = st.columns(3)
        v_symbol = c1.selectbox("Ticker", nifty_data['Symbol'].tolist(), key="v_sym")
        v_qty = c2.number_input("Quantity", min_value=1, value=10, key="v_qty")
        if c3.button("✅ Place Order", use_container_width=True):
            v_hist = fetcher.get_historical_data(v_symbol, period="1y") # Get 1y for better AI verdict
            if not v_hist.empty:
                v_price = v_hist['Close'].iloc[-1]
                # NEW: Get AI Verdict
                v_fundamentals = fetcher.get_fundamental_data(v_symbol)
                verdict = engine.get_ai_verdict(v_symbol, v_hist, v_fundamentals)
                
                st.session_state['virtual_trades'].append({
                    "Symbol": v_symbol,
                    "Entry": round(v_price, 2),
                    "Qty": v_qty,
                    "Date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Verdict": verdict['sentiment'],
                    "Score": verdict['score'],
                    "Reason": verdict['reason']
                })
                st.success(f"Executed Virtual Buy: {v_qty} shares of {v_symbol} @ ₹{v_price:.2f}")
                st.info(f"🤖 **AI Verdict:** {verdict['sentiment']} ({verdict['score']}/10) - {verdict['reason']}")

    if 'virtual_history' not in st.session_state:
        st.session_state['virtual_history'] = []

    if st.session_state['virtual_trades']:
        st.markdown("---")
        st.subheader("💼 Active Virtual Holdings")
        
        for idx, trade in enumerate(st.session_state['virtual_trades']):
            with st.expander(f"📌 {trade['Symbol']} | Qty: {trade['Qty']} | Entry: ₹{trade['Entry']}", expanded=True):
                h = fetcher.get_historical_data(trade['Symbol'], period="1d")
                curr = h['Close'].iloc[-1] if not h.empty else trade['Entry']
                pnl = (curr - trade['Entry']) * trade['Qty']
                pnl_p = ((curr - trade['Entry']) / trade['Entry']) * 100
                
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("LTP", f"₹{curr:.2f}")
                m2.metric("P&L", f"₹{pnl:,.2f}", f"{pnl_p:+.2f}%")
                m3.markdown(f"**AI Verdict:**\n{trade.get('Verdict', 'N/A')} ({trade.get('Score', 5)}/10)")
                
                with m4:
                    if st.button("🔴 Pull Out / Sell", key=f"sell_{idx}", use_container_width=True):
                        # Move to history
                        closed_trade = trade.copy()
                        closed_trade['Exit'] = curr
                        closed_trade['Exit Date'] = datetime.now().strftime("%Y-%m-%d %H:%M")
                        closed_trade['Final P&L %'] = pnl_p
                        
                        # Comparison Logic
                        success = "Correct" if (trade['Score'] >= 6 and pnl_p > 0) or (trade['Score'] <= 4 and pnl_p < 0) else "Incorrect"
                        closed_trade['Comparison'] = f"AI was {success}"
                        
                        st.session_state['virtual_history'].append(closed_trade)
                        st.session_state['virtual_trades'].pop(idx)
                        st.success(f"Sold {trade['Symbol']}! Position closed and moved to History.")
                        st.rerun()

        if st.button("🧹 Clear Active Holdings"):
            st.session_state['virtual_trades'] = []
            st.rerun()

    # --- Trade History Section ---
    if st.session_state['virtual_history']:
        st.markdown("---")
        st.subheader("📜 Virtual Trade History & AI Accuracy")
        h_df = pd.DataFrame(st.session_state['virtual_history'])
        
        # Select columns for display
        cols = ['Symbol', 'Entry', 'Exit', 'Qty', 'Final P&L %', 'Verdict', 'Score', 'Comparison']
        display_h = h_df[cols]
        
        def style_history(row):
            pnl = float(row['Final P&L %'])
            pnl_col = 'color:#16a34a' if pnl >= 0 else 'color:#dc2626'
            comp_col = 'color:#16a34a;font-weight:700;' if 'Correct' in str(row['Comparison']) else 'color:#f59e0b;'
            return ['', '', '', '', pnl_col, '', '', comp_col]

        st.dataframe(display_h.style.apply(style_history, axis=1), use_container_width=True)
        
        if st.button("🗑️ Clear History"):
            st.session_state['virtual_history'] = []
            st.rerun()
    elif not st.session_state['virtual_trades']:
        st.info("Your virtual desk is empty. Place an order above to start paper trading.")
