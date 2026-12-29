"""TASK-6: Run the queries in SQL/search_log_analytics.sql and print the results."""

import re
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipelines import config, search_log  # noqa: E402


def print_table(columns, rows):
    table = [columns] + [["" if v is None else str(v) for v in row] for row in rows]
    widths = [max(len(row[i]) for row in table) for i in range(len(columns))]
    for number, row in enumerate(table):
        print("  ".join(value.ljust(width) for value, width in zip(row, widths)))
        if number == 0:
            print("  ".join("-" * width for width in widths))


def main():
    sql = (config.BASE_DIR / "SQL" / "search_log_analytics.sql").read_text(encoding="utf-8")
    # The file is split as: header, title 1, query 1, title 2, query 2, ...
    parts = re.split(r"^-- name: (.+)$", sql, flags=re.MULTILINE)
    with closing(search_log.connect()) as connection:
        for title, query in zip(parts[1::2], parts[2::2]):
            cursor = connection.execute(query)
            rows = cursor.fetchall()
            print(f"\n=== {title.strip()} ===")
            if rows:
                print_table([column[0] for column in cursor.description], rows)
            else:
                print("No data yet.")


if __name__ == "__main__":
    main()
