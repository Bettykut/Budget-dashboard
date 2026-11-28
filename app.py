import streamlit as st
import pandas as pd
from google.oauth2.service_account import Credentials
import gspread

# ================== SIMPLE LOGIN ==================
st.set_page_config(page_title="Budget vs Actual", layout="wide")

USERNAME = "admin"
PASSWORD = "budget2025"   # ← Change this password

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("Login")
    user = st.text_input("Username")
    pw = st.text_input("Password", type="password")
    if st.button("Login"):
        if user == USERNAME and pw == PASSWORD:
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Wrong username or password")
    st.stop()

# ================== GOOGLE SHEETS CONNECTION ==================
@st.cache_resource
def get_gsheet():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
    client = gspread.authorize(creds)
    return client.open("YourBudgetSheetName")   # ← Change to your sheet name

sheet = get_gsheet()
budget = pd.DataFrame(sheet.worksheet("Budget").get_all_records())
actuals = pd.DataFrame(sheet.worksheet("Actuals").get_all_records())

# ================== DASHBOARD ==================
st.title("Budget vs Actual Dashboard")

months = ["Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"]
selected_month = st.selectbox("Select Month", months, index=0)

# Compact mode
compact = st.toggle("Compact Mode (hide zero rows)", value=True)

# Category filter
all_categories = budget["Category"].tolist()
selected_categories = st.multiselect("Filter Categories", all_categories, default=all_categories)

# Merge data
df = pd.merge(budget[["Category", selected_month]], 
              actuals[["Category", selected_month]], 
              on="Category", suffixes=("_Budget", "_Actual"))

df = df[df["Category"].isin(selected_categories)]

# Calculate variance
df["Variance $"] = df[f"{selected_month}_Actual"] - df[f"{selected_month}_Budget"]
df["Variance %"] = (df["Variance $"] / df[f"{selected_month}_Budget"] * 100).round(1)

# YTD calculation (sum up to selected month)
month_index = months.index(selected_month) + 1
ytd_budget = budget[months[:month_index]].sum(axis=1)
ytd_actual = actuals[months[:month_index]].sum(axis=1)

df["YTD Budget"] = ytd_budget
df["YTD Actual"] = ytd_actual
df["YTD Variance $"] = df["YTD Actual"] - df["YTD Budget"]

if compact:
    df = df[(df[f"{selected_month}_Budget"] != 0) | (df[f"{selected_month}_Actual"] != 0)]

st.dataframe(df.style.format({
    f"{selected_month}_Budget": "${:,.0f}",
    f"{selected_month}_Actual": "${:,.0f}",
    "Variance $": "${:,.0f}",
    "Variance %": "{:.1f}%",
    "YTD Budget": "${:,.0f}",
    "YTD Actual": "${:,.0f}",
    "YTD Variance $": "${:,.0f}",
}), use_container_width=True)
