import duckdb


duckdb.sql("""
    COPY (SELECT * FROM read_csv_auto('website_sessions.csv'))
    TO 'bronze.parquet' (FORMAT PARQUET)
""")


total = duckdb.sql("SELECT COUNT(*) FROM 'bronze.parquet'").fetchall()[0][0]
print("Extract done! bronze.parquet has", total, "rows")