
import duckdb
from pathlib import Path

connection = duckdb.connect(":memory:")

print("\n========== FASHIONBUDDY SQL PROFILING ==========\n")

sql_file = Path("sql/castalog_profiling.sql")
sql_script = sql_file.read_text(encoding="utf-8")

statements = connection.extract_statements(sql_script)

query_count = 0

for statement in statements:
    query = statement.query.strip()

    if not query:
        continue

    try:
        result = connection.execute(query)
        query_count += 1

        print(f"\n{'=' * 55}")
        print(f"STATEMENT {query_count}")
        print(f"{'=' * 55}")

        # Check whether the SQL statement returns a result
        if result.description is not None:
            dataframe = result.df()

            if dataframe.empty:
                print("No records found.")
            else:
                print(dataframe.to_string(index=False))
        else:
            print("SQL statement executed successfully.")

    except Exception as error:
        print(f"ERROR: {error}")
        raise

print("\n==========================================")
print("SQL PROFILING COMPLETED")
print(f"Total statements executed: {query_count}")
print("==========================================")

connection.close()
