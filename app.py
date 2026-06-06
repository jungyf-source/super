import streamlit as st
import pandas as pd
import plotly.express as px
import yaml
import streamlit_authenticator as stauth
from yaml.loader import SafeLoader

st.set_page_config(
    page_title="超市銷售儀表板",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── 載入設定 ──────────────────────────────────────────
with open("config.yaml", encoding="utf-8") as f:
    config = yaml.load(f, Loader=SafeLoader)

authenticator = stauth.Authenticate(
    config["credentials"],
    config["cookie"]["name"],
    config["cookie"]["key"],
    config["cookie"]["expiry_days"],
)

# ── 登入 ──────────────────────────────────────────────
authenticator.login()

auth_status = st.session_state.get("authentication_status")

if auth_status is False:
    st.error("帳號或密碼錯誤，請重試")
    st.stop()

if auth_status is None:
    st.info("請輸入帳號與密碼")
    st.stop()

# ── 以下為已登入後的儀表板 ─────────────────────────────

# ── 載入資料 ──────────────────────────────────────────
@st.cache_data
def load_data():
    import os
    if not os.path.exists("supermarket_sales.csv"):
        st.error("找不到 supermarket_sales.csv，請將資料檔放在同一目錄下再重新執行。")
        st.stop()
    df = pd.read_csv("supermarket_sales.csv")
    df["Date"] = pd.to_datetime(df["Date"])
    return df

df_raw = load_data()

# ── 側邊欄 ────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"### 👋 歡迎，{st.session_state.get('name', '')}！")
    authenticator.logout("登出", location="sidebar")
    st.divider()

    st.markdown("### 篩選條件")

    branch_options = ["全部"] + sorted(df_raw["Branch"].unique().tolist())
    selected_branch = st.selectbox("分店", branch_options)

    product_options = ["全部"] + sorted(df_raw["Product line"].unique().tolist())
    selected_product = st.selectbox("產品類別", product_options)

    customer_options = ["全部"] + sorted(df_raw["Customer type"].unique().tolist())
    selected_customer = st.selectbox("客戶類型", customer_options)

    min_date = df_raw["Date"].min().date()
    max_date = df_raw["Date"].max().date()
    date_range = st.date_input(
        "日期範圍",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

# ── 套用篩選 ──────────────────────────────────────────
df = df_raw.copy()

if selected_branch != "全部":
    df = df[df["Branch"] == selected_branch]

if selected_product != "全部":
    df = df[df["Product line"] == selected_product]

if selected_customer != "全部":
    df = df[df["Customer type"] == selected_customer]

if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start_date, end_date = date_range
    df = df[(df["Date"].dt.date >= start_date) & (df["Date"].dt.date <= end_date)]

# ── 主頁面 ────────────────────────────────────────────
st.title("🏪 超市銷售儀表板")
st.caption(f"資料期間：2019/01/01 – 2019/03/30｜共 {len(df):,} 筆交易")
st.divider()

# KPI 卡片
k1, k2, k3, k4 = st.columns(4)
k1.metric("💰 總營收", f"$ {df['Total'].sum():,.0f}")
k2.metric("📈 總毛利", f"$ {df['gross income'].sum():,.0f}")
k3.metric("🧾 交易筆數", f"{len(df):,} 筆")
k4.metric("🛒 平均客單價", f"$ {df['Total'].mean():,.1f}")

st.divider()

# ── 圖表第一列 ────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("各分店業績比較")
    branch_rev = (
        df.groupby("Branch")["Total"].sum().reset_index()
        .rename(columns={"Branch": "分店", "Total": "營收"})
        .sort_values("分店")
    )
    fig1 = px.bar(
        branch_rev, x="分店", y="營收",
        color="分店",
        color_discrete_map={"A": "#00e5c0", "B": "#4d8fff", "C": "#f59e0b"},
        text_auto=",.0f",
        template="plotly_dark",
    )
    fig1.update_layout(showlegend=False, margin=dict(t=20, b=0))
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("產品類別銷售分布")
    product_rev = (
        df.groupby("Product line")["Total"].sum().reset_index()
        .rename(columns={"Product line": "類別", "Total": "營收"})
    )
    fig2 = px.pie(
        product_rev, names="類別", values="營收",
        color_discrete_sequence=px.colors.qualitative.Set3,
        template="plotly_dark",
        hole=0.35,
    )
    fig2.update_layout(margin=dict(t=20, b=0))
    st.plotly_chart(fig2, use_container_width=True)

# ── 圖表第二列 ────────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.subheader("每日銷售趨勢")
    daily = (
        df.groupby("Date")["Total"].sum().reset_index()
        .rename(columns={"Date": "日期", "Total": "營收"})
    )
    fig3 = px.line(
        daily, x="日期", y="營收",
        line_shape="spline",
        template="plotly_dark",
        color_discrete_sequence=["#00e5c0"],
    )
    fig3.update_traces(fill="tozeroy", fillcolor="rgba(0,229,192,0.1)")
    fig3.update_layout(margin=dict(t=20, b=0))
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.subheader("付款方式分布")
    payment = (
        df.groupby("Payment")["Total"].sum().reset_index()
        .rename(columns={"Payment": "付款方式", "Total": "金額"})
    )
    fig4 = px.pie(
        payment, names="付款方式", values="金額",
        color_discrete_sequence=["#00e5c0", "#4d8fff", "#f59e0b"],
        template="plotly_dark",
        hole=0.35,
    )
    fig4.update_layout(margin=dict(t=20, b=0))
    st.plotly_chart(fig4, use_container_width=True)

# ── 圖表第三列（全寬）────────────────────────────────
st.subheader("各產品類別平均評分")
rating = (
    df.groupby("Product line")["Rating"].mean().reset_index()
    .rename(columns={"Product line": "類別", "Rating": "平均評分"})
    .sort_values("平均評分", ascending=True)
)
fig5 = px.bar(
    rating, x="平均評分", y="類別",
    orientation="h",
    text_auto=".2f",
    template="plotly_dark",
    color="平均評分",
    color_continuous_scale="teal",
    range_x=[0, 10],
)
fig5.update_layout(
    showlegend=False,
    margin=dict(t=20, b=0),
    coloraxis_showscale=False,
)
st.plotly_chart(fig5, use_container_width=True)

# ── 頁尾 ─────────────────────────────────────────────
st.divider()
st.caption("資料來源：supermarket_sales.csv｜2019 Q1")
