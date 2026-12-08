import streamlit as st
import pandas as pd
from supabase import create_client
import plotly.express as px
from streamlit_autorefresh import st_autorefresh

# Supabase credentials
SUPABASE_URL = "https://lcbdukvqbskzcmthjcfn.supabase.co"
SUPABASE_KEY = "sb_secret_hAo3OMZUUV-vBJ5hCz_c1g_MWvzgwet"
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="Banana status Dashboard", layout="wide")

# Fetch data
# response = supabase.table("lora_data").select("*").order("receive_time", desc=False).execute()
# data = response.data
@st.cache_data(ttl=5)
def load_data():
    response = supabase.table("lora_data").select("*").order("receive_time", desc=False).execute()
    return response.data

data = load_data()

if not data:
    st.warning("No data available yet")
    st.stop()

# Convert to DataFrame
df = pd.DataFrame(data)

# Convert timestamp
df['receive_time'] = pd.to_datetime(df['receive_time'])
df = df.sort_values("receive_time") # sort

# --- Graphs ---
st.subheader("📈 Banana status Dashboard")

# 1️⃣ Streamlit selectbox to choose a location
locations = df['sender_id'].unique()

selected_location = st.selectbox("Select Location", options=locations)
# 2️⃣ Filter data by selected location
filtered_df = df[df['sender_id'] == selected_location]

st.write("Selected location:", selected_location)
#st.write("Filtered rows:", filtered_df)


#------Plotly bar graph for the class wise banana counts-------
custom_colors_count = {
    'unripe': 'green',
    'ripe': 'gold',   # nicer yellow
    'overripe': 'saddlebrown',
    'rotten': 'black'
}

fig_count = px.line(
    filtered_df, 
    x='receive_time', 
    y=['unripe', 'ripe', 'overripe', 'rotten'], 
    markers=True, 
    title="Banana count Over Time",
    color_discrete_map=custom_colors_count
    )

fig_count.update_layout(
    xaxis_title="Time", 
    yaxis_title="Count",
    legend=dict(
        title="Colors",       # Legend title
        orientation="h",      # Horizontal legend; use "v" for vertical
        yanchor="bottom",
        y=1.02,
        xanchor="right",
        x=1     
    ))
st.plotly_chart(fig_count,  width='stretch')

#------Plotly line graph for green, yellow, and brown percentages over time----
# Define custom colors for each line
custom_colors_percentage = {
    'green': 'green',
    'yellow': 'gold',   # nicer yellow
    'brown': 'saddlebrown'
}

fig = px.line(
    filtered_df, 
    x='receive_time', 
    y=['green', 'yellow', 'brown'], 
    markers=True, 
    title="Colour percentage Over Time",
    color_discrete_map = custom_colors_percentage
    )

fig.update_layout(
    xaxis_title="Time", 
    yaxis_title="Percentage",
    legend=dict(
        title="Colors",       # Legend title
        orientation="h",      # Horizontal legend; use "v" for vertical
        yanchor="bottom",
        y=1.02,
        xanchor="right",
        x=1     
    ))
st.plotly_chart(fig,  width='stretch')


# --- Table ---
st.subheader("📋 Recent Data")
st.dataframe(filtered_df.tail(5), width = 'stretch')# show last 20 rows

# Auto refresh (simple)
st_autorefresh(interval=2000)