import duckdb

duckdb.sql("""
    COPY (
        SELECT DISTINCT                                   -- DISTINCT removes duplicate rows
            TRIM(session_id) AS session_id,               -- TRIM removes extra spaces
            session_date,
            customer_id,
            store_id,
            device_type,

            -- browser_os looks like "Chrome|Windows", so we split it in two
            SPLIT_PART(browser_os, '|', 1) AS web_browser,
            SPLIT_PART(browser_os, '|', 2) AS operating_system,
            SPLIT_PART(browser_os, '|', 1) || ' - ' || SPLIT_PART(browser_os, '|', 2) AS browser_and_os,

            session_purchase_made,
            COALESCE(session_duration_minutes, 0) AS session_duration_minutes,  -- empty -> 0
            session_pages_visited,
            session_quality_score
        FROM 'bronze.parquet'
        WHERE session_id IS NOT NULL                      -- remove rows with no id
          AND COALESCE(session_duration_minutes, 0) >= 0  -- remove negative durations
    )
    TO 'silver.parquet' (FORMAT PARQUET)
""")

before = duckdb.sql("SELECT COUNT(*) FROM 'bronze.parquet'").fetchall()[0][0]
after = duckdb.sql("SELECT COUNT(*) FROM 'silver.parquet'").fetchall()[0][0]
print("Transform done!")
print("Bronze rows:", before)
print("Silver rows:", after)