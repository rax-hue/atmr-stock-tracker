import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------
st.set_page_config(page_title="カブ価管理アプリ (ATMR)", layout="wide")
DATA_FILE = os.path.join(os.path.dirname(__file__), "stock_prices.csv")

# Added Sunday at the beginning
DAYS = ["日", "月", "火", "水", "木", "金", "土"]
PERIODS = ["午前", "午後"]

# ---------------------------------------------------------
# Data Management
# ---------------------------------------------------------
def load_data():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    else:
        # Initialize empty DataFrame with defined columns
        return pd.DataFrame(columns=["Week_ID", "Day", "Period", "Price"])

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

def get_next_week_id(df):
    if df.empty:
        return 1
    return df["Week_ID"].max() + 1

# ---------------------------------------------------------
# UI & Logic
# ---------------------------------------------------------
st.title("💰 カブ価チャート (ATMR)")
st.markdown("月曜日から土曜日の午前・午後のカブ価を記録・可視化します。")

df = load_data()

# --- Input Section ---
with st.sidebar:
    st.header("データ入力")
    
    # Removed st.form to allow dynamic updates based on Day selection
    
    current_week_id = df["Week_ID"].max() if not df.empty else 1
    
    week_input = st.number_input("週ID", min_value=1, value=int(current_week_id), step=1)
    day_input = st.selectbox("曜日", DAYS)
    
    # Dynamic Label and Options for Sunday
    if day_input == "日":
        period_options = ["午前"] # Sunday is purchase price, usually only one slot
        price_label = "購入価格"
    else:
        period_options = PERIODS
        price_label = "カブ価"
    
    period_input = st.selectbox("時間帯", period_options)
    price_input = st.number_input(price_label, min_value=0, step=1)
    
    if st.button("保存", type="primary"):
        # Create new record
        new_record = {
            "Week_ID": week_input,
            "Day": day_input,
            "Period": period_input,
            "Price": price_input
        }
        
        # Remove existing duplicate entry for same slot if exists
        mask = (df["Week_ID"] == week_input) & (df["Day"] == day_input) & (df["Period"] == period_input)
        
        if mask.any():
            df.loc[mask, "Price"] = price_input
            st.info(f"週{week_input} {day_input}曜日 {period_input} のデータを更新しました。")
        else:
            df = pd.concat([df, pd.DataFrame([new_record])], ignore_index=True)
            st.success("データを追加しました。")
        
        save_data(df)
        st.rerun() # Rerun to update chart immediately

# --- Visualization Section ---

# Filter by Week ID
if not df.empty:
    all_weeks = sorted(df["Week_ID"].unique(), reverse=True)
    selected_week = st.selectbox("表示する週を選択", all_weeks)
    
    week_df = df[df["Week_ID"] == selected_week].copy()
    
    # Sort Logic: Create a sort key
    # Day index: Sun=0, Mon=1...
    # Score = Day_Index * 2 + Period_Index
    day_map = {day: i for i, day in enumerate(DAYS)}
    period_map = {period: i for i, period in enumerate(PERIODS)} # Note: Sun AM will map to 0
    
    week_df["SortKey"] = week_df.apply(lambda row: day_map.get(row["Day"], 0) * 2 + period_map.get(row["Period"], 0), axis=1)
    week_df = week_df.sort_values("SortKey")
    
    # Create Labels for X-axis
    # For Sunday, maybe just "日曜・購入" or similar? Or just keep standard Format.
    # User asked for "Title Purchase Price" which we handled in Input. 
    # For chart label, let's make it clear.
    
    def format_label(row):
        if row["Day"] == "日":
            return "日曜 (購入)"
        return f"{row['Day']}・{row['Period']}"

    week_df["Label"] = week_df.apply(format_label, axis=1)
    
    # --- Chart ---
    st.subheader(f"週{selected_week} の推移")
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=week_df["Label"],
        y=week_df["Price"],
        mode='lines+markers',
        name='カブ価',
        line=dict(width=3, color='#00CC96'),
        marker=dict(size=10)
    ))
    
    # Logarithmic Scale
    fig.update_layout(
        yaxis_type="log",
        title="カブ価変動 (対数ログスケール)",
        xaxis_title="曜日・時間",
        yaxis_title="カブ価 (Log)",
        height=500,
        template="plotly_dark"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # --- Data Table ---
    with st.expander("詳細データを見る"):
        st.dataframe(week_df[["Day", "Period", "Price"]], use_container_width=True)

else:
    st.info("データがありません。サイドバーからカブ価を入力してください。")

# Clear Data Option
with st.sidebar:
    st.markdown("---")
    if st.button("全データを削除"):
        if os.path.exists(DATA_FILE):
            os.remove(DATA_FILE)
            st.rerun()
