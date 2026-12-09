import os
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

# 1. PROJECT CONFIGURATION

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

st.set_page_config(
    page_title="API Data Engineering Dashboard",
    page_icon="📊",
    layout="wide"
)

# 2. DATABASE CONNECTION
@st.cache_resource
def get_database_engine():

    database_url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5433")),
        database=os.getenv("DB_NAME")
    )
    return create_engine(database_url, pool_pre_ping=True)

# 3. FETCH DATA FROM POSTGRESQL
@st.cache_data(ttl=60)
def fetch_posts():
    engine = get_database_engine()
    query = text("""
        SELECT
            id,
            user_id,
            title,
            body,
            title_length,
            body_word_count,
            extracted_at
        FROM posts
        ORDER BY id
    """)

    with engine.connect() as connection:
        df = pd.read_sql_query(query, connection)

    return df

# 4. DASHBOARD HEADER
st.title("📊 API Data Engineering Dashboard")

st.write(
    "An interactive dashboard to explore API data "
    "and monitor data pipeline results."
)

st.divider()

# 5. LOAD DATA

try:
    df = fetch_posts()

except Exception as error:
    st.error(f"Unable to connect to PostgreSQL: {error}")
    st.stop()

if df.empty:
    st.warning(
        "No data available. Run the ETL pipeline first."
    )
    st.stop()

# 6. KPI CALCULATIONS

total_posts = len(df)
total_users = df["user_id"].nunique()

average_words = round(
    df["body_word_count"].mean(), 2
)

latest_extraction = df["extracted_at"].max()

# 7. DISPLAY KPI CARDS

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Posts",
    total_posts
)

col2.metric(
    "Total Users",
    total_users
)

col3.metric(
    "Average Words",
    average_words
)

col4.metric(
    "Latest Extraction",
    str(latest_extraction)[:16]
)
st.divider()

# 8. POSTS BY USER CHART

st.subheader("Posts Created by Each User")

user_posts = (
    df.groupby("user_id")
    .size()
    .reset_index(name="total_posts")
)

fig1 = px.bar(
    user_posts,
    x="user_id",
    y="total_posts",
    title="Number of Posts per User",
    labels={
        "user_id": "User ID",
        "total_posts": "Total Posts"
    },
    text="total_posts"
)

st.plotly_chart(fig1, use_container_width=True)

# 9. AVERAGE WORD COUNT BY USER

st.subheader("Average Word Count by User")

user_average = (
    df.groupby("user_id")["body_word_count"]
    .mean()
    .reset_index(name="average_words")
)

fig2 = px.bar(
    user_average,
    x="user_id",
    y="average_words",
    title="Average Words per User",
    labels={
        "user_id": "User ID",
        "average_words": "Average Word Count"
    }
)

st.plotly_chart(fig2, use_container_width=True)

# 10. DISPLAY POSTS TABLE
st.subheader("Posts Data")

selected_user = st.selectbox(
    "Filter by User ID",
    ["All Users"] + sorted(df["user_id"].unique().tolist())
)

filtered_df = df.copy()

if selected_user != "All Users":
    filtered_df = filtered_df[
        filtered_df["user_id"] == selected_user
    ]

search_text = st.text_input("Search post titles")

if search_text:
    filtered_df = filtered_df[
        filtered_df["title"].str.contains(
            search_text,
            case=False,
            na=False
        )
    ]

st.dataframe(
    filtered_df,
    use_container_width=True,
    hide_index=True
)
