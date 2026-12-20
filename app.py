import streamlit as st
import duckdb

st.set_page_config(page_title="Website Sessions Dashboard", layout="wide")
st.title("Website Sessions Dashboard")


# ---------- A small helper to run a SQL query ----------
def run_query(sql):
    """Runs a SQL query and returns the rows as a list."""
    return duckdb.sql(sql).fetchall()


def to_chart(rows):
    """Turns query rows into the format st.bar_chart understands.
    Each row is (label, number)."""
    return {
        "label": [row[0] for row in rows],
        "value": [row[1] for row in rows],
    }


# ---------- Sidebar filters ----------
st.sidebar.header("Filters")

# Get the list of browsers and devices from the data
browser_list = [r[0] for r in run_query("SELECT DISTINCT web_browser FROM 'silver.parquet' ORDER BY 1")]
device_list = [r[0] for r in run_query("SELECT DISTINCT device_type FROM 'silver.parquet' ORDER BY 1")]

# Let the user pick (all are selected at the start)
chosen_browsers = st.sidebar.multiselect("Browser", browser_list, default=browser_list)
chosen_devices = st.sidebar.multiselect("Device", device_list, default=device_list)

# Stop if the user unselected everything
if len(chosen_browsers) == 0 or len(chosen_devices) == 0:
    st.warning("Please pick at least one browser and one device.")
    st.stop()

# Turn ['Chrome', 'Edge'] into "'Chrome', 'Edge'" so we can use it inside SQL
browsers_sql = ", ".join("'" + b + "'" for b in chosen_browsers)
devices_sql = ", ".join("'" + d + "'" for d in chosen_devices)

# This WHERE is added to every query so the filters work everywhere
where = f"WHERE web_browser IN ({browsers_sql}) AND device_type IN ({devices_sql})"


# ---------- Top numbers (KPIs) ----------
total_sessions = run_query(f"SELECT COUNT(*) FROM 'silver.parquet' {where}")[0][0]

purchases = run_query(
    f"SELECT COUNT(*) FROM 'silver.parquet' {where} AND session_purchase_made = TRUE"
)[0][0]

avg_duration = run_query(
    f"SELECT ROUND(AVG(session_duration_minutes), 1) FROM 'silver.parquet' {where}"
)[0][0]

avg_pages = run_query(
    f"SELECT ROUND(AVG(session_pages_visited), 1) FROM 'silver.parquet' {where}"
)[0][0]

if total_sessions == 0:
    st.info("No data for these filters.")
    st.stop()

purchase_rate = round(purchases / total_sessions * 100, 1)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Sessions", total_sessions)
col2.metric("Purchase Rate", f"{purchase_rate}%")
col3.metric("Avg Duration (min)", avg_duration)
col4.metric("Avg Pages Visited", avg_pages)


# ---------- Charts ----------
left, right = st.columns(2)

# Chart 1: how many sessions for each browser + OS
with left:
    st.subheader("Sessions by Browser and OS")
    rows = run_query(f"""
        SELECT browser_and_os, COUNT(*)
        FROM 'silver.parquet' {where}
        GROUP BY browser_and_os
        ORDER BY COUNT(*) DESC
    """)
    st.bar_chart(to_chart(rows), x="label", y="value")

# Chart 2: average session duration for each device
with right:
    st.subheader("Average Duration by Device (minutes)")
    rows = run_query(f"""
        SELECT device_type, ROUND(AVG(session_duration_minutes), 1)
        FROM 'silver.parquet' {where}
        GROUP BY device_type
    """)
    st.bar_chart(to_chart(rows), x="label", y="value")

left, right = st.columns(2)

# Chart 3: purchase rate (%) for each browser
with left:
    st.subheader("Purchase Rate (%) by Browser")
    rows = run_query(f"""
        SELECT web_browser,
               ROUND(100.0 * SUM(CASE WHEN session_purchase_made THEN 1 ELSE 0 END) / COUNT(*), 1)
        FROM 'silver.parquet' {where}
        GROUP BY web_browser
    """)
    st.bar_chart(to_chart(rows), x="label", y="value")

# Chart 4: number of sessions each month
with right:
    st.subheader("Sessions per Month")
    rows = run_query(f"""
        SELECT STRFTIME(session_date, '%Y-%m'), COUNT(*)
        FROM 'silver.parquet' {where}
        GROUP BY 1
        ORDER BY 1
    """)
    st.line_chart(to_chart(rows), x="label", y="value")


# ---------- Table ----------
st.subheader("Top 10 Longest Sessions")
rows = run_query(f"""
    SELECT session_id, device_type, browser_and_os, session_duration_minutes
    FROM 'silver.parquet' {where}
    ORDER BY session_duration_minutes DESC
    LIMIT 10
""")
table = [
    {"Session": r[0], "Device": r[1], "Browser - OS": r[2], "Minutes": r[3]}
    for r in rows
]
st.dataframe(table, hide_index=True)