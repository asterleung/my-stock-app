import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import feedparser
import urllib.parse

# --- 頁面設定 ---
st.set_page_config(page_title="HKUS 專業股票研報", layout="wide")
st.title("🇭🇰🇺🇸 HKUS 專業股票研報 (目標價+潛在漲幅版)")

# --- 1. 輔助函數 ---
def get_google_news(ticker):
    query = f"{ticker} stock"
    safe_query = urllib.parse.quote(query)
    rss_url = f"https://news.google.com/rss/search?q={safe_query}&hl=en-US&gl=US&ceid=US:en"
    feed = feedparser.parse(rss_url)
    return feed.entries

# --- 2. 核心邏輯：生成長篇詳盡報告 ---
def generate_comprehensive_report(stock_name, ticker, price, df, info):
    report = []
    
    # 提取數據
    ma50 = df['MA50'].iloc[-1]
    ma200 = df['MA200'].iloc[-1]
    rsi = df['RSI'].iloc[-1]
    macd = df['MACD'].iloc[-1]
    macd_hist = df['MACD_Hist'].iloc[-1]
    vol_ratio = df['Volume'].iloc[-1] / df['Volume'].rolling(20).mean().iloc[-1]
    
    pe = info.get('trailingPE', None)
    high_52 = info.get('fiftyTwoWeekHigh', price)
    t_mean = info.get('targetMeanPrice', None)

    # --- 第一章：投資總結 ---
    score = 0
    if price > ma50: score += 1
    if price > ma200: score += 1
    if macd_hist > 0: score += 1
    if rsi < 70 and rsi > 40: score += 1
    
    sentiment = "中性觀望"
    if score >= 3: sentiment = "積極看好 (Strong Bullish)"
    elif score <= 1: sentiment = "謹慎看空 (Bearish)"
        
    report.append(f"### 🧐 1. 投資總結：{sentiment}")
    report.append(f"**{stock_name} ({ticker})** 目前的技術評分為 **{score}/4** 分。")
    if score >= 3:
        report.append("目前的市場結構屬於強勢多頭，資金流入明顯，技術指標大部分呈現正面訊號。")
    elif score <= 1:
        report.append("目前的市場結構疲弱，賣壓沉重，技術指標顯示空頭主導，建議以防守為主。")
    else:
        report.append("目前多空勢力均衡，股價處於震盪整理階段。")

    # --- 第二章：趨勢結構深度分析 ---
    report.append("---")
    report.append("### 📈 2. 趨勢結構分析")
    
    if price > ma50 > ma200:
        report.append(f"- **均線排列：** 股價穩站於 50日線 (${ma50:.2f}) 及 200日牛熊線 (${ma200:.2f}) 之上，形成標準的「多頭排列」。")
    elif price < ma50 < ma200:
        report.append(f"- **均線排列：** 股價受制於 50日線 (${ma50:.2f}) 及 200日線 (${ma200:.2f})，形成「空頭蓋頭」。")
    elif price > ma200 and price < ma50:
        report.append(f"- **中期調整：** 長線趨勢 (200日線) 仍向上，但股價跌破 50日線，顯示中期動能轉弱。")
    else:
        report.append(f"- **趨勢不明：** 均線糾結，方向未明。")

    drop_high = ((high_52 - price) / high_52) * 100
    report.append(f"- **區間位置：** 目前股價距離 52 週高位下跌約 **{drop_high:.1f}%**。")

    # --- 第三章：動能與籌碼 ---
    report.append("---")
    report.append("### ⚡ 3. 動能與籌碼解讀")
    
    report.append(f"- **RSI 強弱指標 ({rsi:.1f})：**")
    if rsi > 70: report.append("  > 🔥 **極度超買：** 短期內買盤過熱，不建議此刻追高。")
    elif rsi < 30: report.append("  > 💎 **極度超賣：** 短期內恐慌性拋售過度，激進投資者可留意反彈。")
    else: report.append("  > ⚖️ **中性區域：** 指標處於合理範圍。")

    report.append(f"- **MACD 趨勢指標：**")
    if macd_hist > 0: report.append(f"  > 🚀 **多頭主導：** MACD 柱狀圖為紅色，趨勢向上。")
    else: report.append(f"  > 🧊 **空頭主導：** MACD 柱狀圖為綠色，趨勢向下。")

    report.append(f"- **成交量狀態：** 今日成交量是 20日均量的 **{vol_ratio:.1f} 倍**。")

    # --- 第四章：估值與操作建議 ---
    report.append("---")
    report.append("### 🛡️ 4. 估值與操作建議")
    
    if pe:
        report.append(f"- **本益比 (PE)：** {pe:.2f}。")
        if pe > 40: report.append("  > 💰 **評價昂貴：** 市場給予高預期，波動風險較大。")
        elif pe < 15: report.append("  > 🏷️ **評價低廉：** 處於價值窪地，具備安全邊際。")
    
    if t_mean:
        upside = ((t_mean - price) / price) * 100
        report.append(f"- **華爾街共識：** 分析師平均目標價為 **${t_mean:.2f}**，隱含潛在漲幅 **{upside:.1f}%**。")

    report.append("\n**💡 綜合建議：**")
    if score >= 3:
        report.append("> **策略：** 趨勢強勁，適合順勢持有，跌破 50MA 止賺。")
    elif score <= 1:
        report.append("> **策略：** 趨勢已壞，建議反彈減碼，保留現金。")
    else:
        report.append("> **策略：** 區間震盪，建議高拋低吸。")

    return "\n".join(report)

# --- 3. 主程式 ---
with st.sidebar:
    st.header("🔍 股票搜尋")
    ticker = st.text_input("輸入代號 (港股加 .HK)", "NVDA").upper()
    
    st.divider()
    st.header("⚙️ 圖表設定")
    overlays = st.multiselect("主圖指標", ["50MA", "200MA", "Bollinger"], default=["50MA", "200MA"])
    oscillator = st.selectbox("副圖指標", ["MACD", "RSI", "Volume"], index=0)
    show_benchmark = st.checkbox("顯示大市對比", value=False)

try:
    # 獲取數據
    stock = yf.Ticker(ticker)
    df = stock.history(period="2y")
    info = stock.info
    
    if not df.empty:
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)

        # 計算指標
        df['MA50'] = df['Close'].rolling(50).mean()
        df['MA200'] = df['Close'].rolling(200).mean()
        
        # Bollinger
        df['BB_Mid'] = df['Close'].rolling(20).mean()
        df['BB_Std'] = df['Close'].rolling(20).std()
        df['BB_Up'] = df['BB_Mid'] + 2 * df['BB_Std']
        df['BB_Low'] = df['BB_Mid'] - 2 * df['BB_Std']

        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        # MACD
        exp12 = df['Close'].ewm(span=12, adjust=False).mean()
        exp26 = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp12 - exp26
        df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Hist'] = df['MACD'] - df['Signal']

        current_price = df['Close'].iloc[-1]
        stock_name = info.get('longName', ticker)
        
        # --- 獲取目標價數據 (重點修改) ---
        t_mean = info.get('targetMeanPrice', None) # 分析師平均目標價

        # --- 介面佈局 ---
        st.header(f"🏢 {stock_name} ({ticker})")
        
        # 【重點修改】使用 5 個欄位來顯示關鍵數字
        c1, c2, c3, c4, c5 = st.columns(5)
        
        # 1. 現價
        c1.metric("最新股價", f"${current_price:.2f}", delta=f"{(current_price - df['Close'].iloc[-2]):.2f}")
        
        # 2. 目標價 (新增)
        if t_mean:
            c2.metric("🎯 目標價 (平均)", f"${t_mean:.2f}")
        else:
            c2.metric("🎯 目標價", "N/A")
            
        # 3. 潛在漲幅 (新增)
        if t_mean:
            upside = ((t_mean - current_price) / current_price) * 100
            # 使用 delta 讓正數變綠色，負數變紅色
            c3.metric("🚀 潛在漲幅", f"{upside:.2f}%", delta=f"{upside:.2f}%")
        else:
            c3.metric("🚀 潛在漲幅", "N/A")

        # 4. 本益比
        c4.metric("本益比 (PE)", f"{info.get('trailingPE', 0):.2f}")
        
        # 5. RSI
        c5.metric("RSI 強弱", f"{df['RSI'].iloc[-1]:.1f}")

        # --- 詳細分析報告 ---
        st.write("---")
        with st.expander("📖 點擊查看【深度 AI 研報】 (超過 500字分析)", expanded=True):
            report_content = generate_comprehensive_report(stock_name, ticker, current_price, df, info)
            st.markdown(report_content)

        # --- 圖表區 ---
        st.write("---")
        tab1, tab2, tab3 = st.tabs(["📊 技術走勢", "💰 業績", "📰 新聞"])

        with tab1:
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.7, 0.3])
            
            if show_benchmark:
                bench_ticker = "^HSI" if ".HK" in ticker else "^GSPC"
                bench_df = yf.download(bench_ticker, start=df.index[0], end=df.index[-1], progress=False)
                if isinstance(bench_df.columns, pd.MultiIndex): bench_df.columns = bench_df.columns.get_level_values(0)
                stock_norm = (df['Close'] / df['Close'].iloc[0] - 1) * 100
                bench_norm = (bench_df['Close'] / bench_df['Close'].iloc[0] - 1) * 100
                fig.add_trace(go.Scatter(x=df.index, y=stock_norm, name=f"{ticker} %", line=dict(color='green')), row=1, col=1)
                fig.add_trace(go.Scatter(x=bench_df.index, y=bench_norm, name="大市 %", line=dict(color='gray', dash='dot')), row=1, col=1)
            else:
                fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name="K線"), row=1, col=1)
                if "50MA" in overlays: fig.add_trace(go.Scatter(x=df.index, y=df['MA50'], name="50MA", line=dict(color='orange')), row=1, col=1)
                if "200MA" in overlays: fig.add_trace(go.Scatter(x=df.index, y=df['MA200'], name="200MA", line=dict(color='red')), row=1, col=1)
                if "Bollinger" in overlays: 
                    fig.add_trace(go.Scatter(x=df.index, y=df['BB_Up'], name="BB Upper", line=dict(color='blue', width=1)), row=1, col=1)
                    fig.add_trace(go.Scatter(x=df.index, y=df['BB_Low'], name="BB Lower", line=dict(color='blue', width=1)), row=1, col=1)

            if oscillator == "MACD":
                colors = ['green' if val >= 0 else 'red' for val in df['MACD_Hist']]
                fig.add_trace(go.Bar(x=df.index, y=df['MACD_Hist'], marker_color=colors, name="MACD"), row=2, col=1)
                fig.add_trace(go.Scatter(x=df.index, y=df['MACD'], line=dict(color='blue'), name="MACD"), row=2, col=1)
                fig.add_trace(go.Scatter(x=df.index, y=df['Signal'], line=dict(color='orange'), name="Signal"), row=2, col=1)
            elif oscillator == "RSI":
                fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], line=dict(color='purple'), name="RSI"), row=2, col=1)
                fig.add_hline(y=70, line_dash="dot", row=2, col=1)
                fig.add_hline(y=30, line_dash="dot", row=2, col=1)
            elif oscillator == "Volume":
                colors = ['red' if o > c else 'green' for o, c in zip(df['Open'], df['Close'])]
                fig.add_trace(go.Bar(x=df.index, y=df['Volume'], marker_color=colors, name="Volume"), row=2, col=1)

            fig.update_layout(height=600, xaxis_rangeslider_visible=False)
            st.plotly_chart(fig, use_container_width=True)

        with tab2:
            try:
                fin = stock.financials
                if not fin.empty:
                    fin = fin.T.head(4).iloc[::-1]
                    fig_fin = go.Figure()
                    fig_fin.add_trace(go.Bar(x=fin.index, y=fin.get('Total Revenue', []), name='營收', marker_color='royalblue'))
                    if 'Net Income' in fin.columns: fig_fin.add_trace(go.Bar(x=fin.index, y=fin['Net Income'], name='淨利', marker_color='green'))
                    st.plotly_chart(fig_fin, use_container_width=True)
                else: st.warning("無數據")
            except: st.error("獲取失敗")

        with tab3:
            try:
                news = get_google_news(ticker)
                for item in news[:5]: st.write(f"[{item.title}]({item.link})")
            except: st.write("暫無新聞")

    else: st.error("找不到數據")

except Exception as e: st.error(f"錯誤: {e}")