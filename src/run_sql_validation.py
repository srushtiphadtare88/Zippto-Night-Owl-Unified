
from pathlib import Path
import duckdb
import sqlglot

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"
SQL_PATH = PROJECT_DIR / "sql" / "report_validation.sql"

con = duckdb.connect(str(DB_PATH), read_only=True)

sql_text = SQL_PATH.read_text(encoding="utf-8")

# Parse SQL properly so semicolons inside comments
# do not accidentally split queries.
statements = sqlglot.parse(sql_text, read="duckdb")

print("\n======================================")
print("ZIPPTO NIGHT OWL REPORT VALIDATION")
print("======================================")

for number, parsed_statement in enumerate(statements, start=1):
    if parsed_statement is None:
        continue

    statement = parsed_statement.sql(dialect="duckdb")

    print(f"\n--- VALIDATION QUERY {number} ---")

    try:
        result = con.execute(statement)

        if result.description is None:
            print("Statement executed successfully.")
            continue

        columns = [item[0] for item in result.description]
        rows = result.fetchall()

        print("Columns:", columns)

        for row in rows:
            print(row)

        if not rows:
            print("No rows returned.")

    except Exception as error:
        print("ERROR:", error)

con.close()

print("\n======================================")
print("SQL VALIDATION RUN FINISHED")
print("======================================")
