import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
import time
import math
from datetime import datetime

# --- CONFIG & STYLING ---
st.set_page_config(page_title="MedTracer Pro", page_icon="💊", layout="centered")

st.markdown("""
    <style>
    .stButton > button {
        border-radius: 20px;
        height: 5em;
        background-color: #2e7d32;
        color: white;
        font-weight: bold;
        border: none;
    }
    [data-testid="stMetricValue"] { color: #00d4ff; }
    </style>
    """, unsafe_allow_html=True)

# --- PHARMA ENGINE ---
def calculate_level(dose_mg, hours_ago, half_life, absorption_time):
    if hours_ago <= 0: return 0
    ke = 0.693 / half_life
    ka = 0.693 / (absorption_time if absorption_time > 0 else 0.1)
    try:
        C = dose_mg * (ka / (ka - ke)) * (math.exp(-ke * hours_ago) - math.exp(-ka * hours_ago))
        return max(0, C)
    except: return 0

# --- CLOUD CONNECTION ---
conn = st.connection("gsheets", type=GSheetsConnection)

def get_data():
    return conn.read(ttl="0")

# --- APP UI ---
st.title("🛡️ MedTracer Cloud")

# 1. Load Data from Google Sheets
try:
    df = get_data()
except:
    df = pd.DataFrame(columns=["DrugName", "Amount", "Timestamp", "Note"])

# 2. Top Stats Card
if not df.empty:
    # Set constants for your specific tracking
    HL = 42.0
    PK = 1.5
    now = time.time()
    
    # Calculate current level from all rows
    current_total = 0
    for _, row in df.iterrows():
        # Convert stored timestamp back to hours ago
        d_time = datetime.strptime(row['Timestamp'], "%Y-%m-%d %H:%M").timestamp()
        h_ago = (now - d_time) / 3600
        current_total += calculate_level(row['Amount'], h_ago, HL, PK)
    
    st.metric("Active Clonazepam", f"{round(current_total, 4)} mg")
else:
    st.info("No doses logged yet. Start below!")

st.divider()

# 3. Quick Log Grid (Structural fix for Mobile)
st.subheader("Quick Log")
col1, col2 = st.columns(2)

def log_dose(amount, note="Quick Log"):
    new_entry = pd.DataFrame([{
        "DrugName": "Clonazepam",
        "Amount": amount,
        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Note": note
    }])
    updated_df = pd.concat([df, new_entry], ignore_index=True)
    conn.update(data=updated_df)
    st.success(f"Logged {amount}mg to Cloud!")
    time.sleep(1)
    st.rerun()

with col1:
    if st.button("💊 0.25 mg"):
        log_dose(0.25)

with col2:
    if st.button("💊 0.12 mg"):
        log_dose(0.12)

# 4. History Expander
with st.expander("📜 Full History"):
    st.dataframe(df.sort_index(ascending=False), use_container_width=True)