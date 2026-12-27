
from pathlib import Path
import duckdb


# =========================================================
# PROJECT SETTINGS
# =========================================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

DEFAULT_RAW_DIR = PROJECT_DIR / "data" / "raw"
DEFAULT_PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
DEFAULT_DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"

EXPECTED_EXPERIMENT_USERS = 42_000

EXPECTED_EXPERIMENT_GROUPS = {
    "control",
    "free_delivery"
}

REQUIRED_TABLES = [
    "delivered_orders",
    "all_clean_orders",
    "customers",
    "stores",
    "riders",
    "experiment_assignment",
    "cost_rider_by_hour"
]

REQUIRED_DELIVERED_COLUMNS = {
    "customer_id",
    "is_post_launch",
    "is_night",
    "gmv",
    "delivery_fee",
    "cm_before_store_after_refund",
    "week_num"
}


# =========================================================
# PATH HANDLING
# =========================================================

def resolve_project_path(path):
    """
    Resolve relative paths from the project root.
    Absolute paths are preserved.
    """

    path = Path(path)

    if not path.is_absolute():
        path = PROJECT_DIR / path

    return path.resolve()


# =========================================================
# FILE VALIDATION
# =========================================================

def validate_input_files(raw_dir, processed_dir):

    required_files = {
        processed_dir / "delivered_orders.parquet",
        processed_dir / "all_clean_orders.parquet",
        raw_dir / "customers.csv",
        raw_dir / "stores.csv",
        raw_dir / "riders.csv",
        raw_dir / "experiment_assignment.csv",
        raw_dir / "cost_rider_by_hour.csv"
    }

    missing_files = [
        file for file in required_files
        if not file.is_file()
    ]

    if missing_files:
        details = "\n".join(
            f"  - {file}" for file in missing_files
        )

        raise FileNotFoundError(
            "The following required files are missing:\n"
            f"{details}\n\n"
            "Check your data/raw and data/processed folders."
        )


# =========================================================
# DATABASE VALIDATION
# =========================================================

def validate_database(con):

    print("\n" + "=" * 65)
    print("DATABASE VALIDATION")
    print("=" * 65)

    # -----------------------------------------------------
    # 1. Check required tables
    # -----------------------------------------------------

    available_tables = {
        row[0]
        for row in con.execute("SHOW TABLES").fetchall()
    }

    missing_tables = (
        set(REQUIRED_TABLES) - available_tables
    )

    if missing_tables:
        raise ValueError(
            f"Missing database tables: {sorted(missing_tables)}"
        )

    print("\nAll required tables are available.")

    # -----------------------------------------------------
    # 2. Check row counts
    # -----------------------------------------------------

    print("\nTable row counts:")

    row_counts = {}

    for table_name in REQUIRED_TABLES:

        count = con.execute(
            f'SELECT COUNT(*) FROM "{table_name}"'
        ).fetchone()[0]

        row_counts[table_name] = count

        print(f"  {table_name:<25} {count:>12,}")

        if count == 0:
            raise ValueError(
                f"Table '{table_name}' is empty."
            )

    # -----------------------------------------------------
    # 3. Check delivered_orders schema
    # -----------------------------------------------------

    delivered_columns = {
        row[0]
        for row in con.execute(
            "DESCRIBE delivered_orders"
        ).fetchall()
    }

    missing_columns = (
        REQUIRED_DELIVERED_COLUMNS - delivered_columns
    )

    if missing_columns:
        raise ValueError(
            "Missing required delivered_orders columns: "
            f"{sorted(missing_columns)}"
        )

    print("\nDelivered orders schema validation passed.")

    # -----------------------------------------------------
    # 4. Validate experiment assignment
    # -----------------------------------------------------

    assignment_check = con.execute("""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT customer_id) AS unique_users,
            COUNT(*) FILTER (
                WHERE customer_id IS NULL
            ) AS null_customer_ids,
            COUNT(*) FILTER (
                WHERE experiment_group IS NULL
            ) AS null_groups,
            COUNT(*) FILTER (
                WHERE experiment_group NOT IN (
                    'control',
                    'free_delivery'
                )
            ) AS invalid_groups,
            COUNT(*) FILTER (
                WHERE experiment_group = 'control'
            ) AS control_users,
            COUNT(*) FILTER (
                WHERE experiment_group = 'free_delivery'
            ) AS treatment_users
        FROM experiment_assignment
    """).df()

    print("\nExperiment assignment validation:")
    print(assignment_check.to_string(index=False))

    check = assignment_check.iloc[0]

    if check["null_customer_ids"] > 0:
        raise ValueError(
            "Experiment assignment contains NULL customer IDs."
        )

    if check["null_groups"] > 0:
        raise ValueError(
            "Experiment assignment contains NULL experiment groups."
        )

    if check["invalid_groups"] > 0:
        raise ValueError(
            "Experiment assignment contains invalid group names."
        )

    if check["total_rows"] != check["unique_users"]:
        raise ValueError(
            "Duplicate customer IDs found in experiment_assignment."
        )

    if check["unique_users"] != EXPECTED_EXPERIMENT_USERS:
        raise ValueError(
            "Unexpected experiment assignment size. "
            f"Expected {EXPECTED_EXPERIMENT_USERS:,}, "
            f"found {check['unique_users']:,}."
        )

    if (
        check["control_users"] == 0
        or check["treatment_users"] == 0
    ):
        raise ValueError(
            "One or both experiment groups have no users."
        )

    print("\nExperiment assignment validation passed.")

    return row_counts


# =========================================================
# BUILD DUCKDB DATABASE
# =========================================================

def build_duckdb(
    raw_dir=DEFAULT_RAW_DIR,
    processed_dir=DEFAULT_PROCESSED_DIR,
    db_path=DEFAULT_DB_PATH
):

    raw_dir = resolve_project_path(raw_dir)
    processed_dir = resolve_project_path(processed_dir)
    db_path = resolve_project_path(db_path)

    # -----------------------------------------------------
    # 1. Check folders and files
    # -----------------------------------------------------

    db_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    validate_input_files(
        raw_dir,
        processed_dir
    )

    delivered_file = (
        processed_dir / "delivered_orders.parquet"
    )

    all_orders_file = (
        processed_dir / "all_clean_orders.parquet"
    )

    print("\n" + "=" * 65)
    print("ZIPPTO NIGHT OWL - DUCKDB DATABASE BUILDER")
    print("=" * 65)

    print(f"\nProject folder: {PROJECT_DIR}")
    print(f"Raw data folder: {raw_dir}")
    print(f"Processed data folder: {processed_dir}")
    print(f"Database location: {db_path}")

    # -----------------------------------------------------
    # 2. Connect to DuckDB
    # -----------------------------------------------------

    con = duckdb.connect(str(db_path))

    try:

        con.execute("BEGIN TRANSACTION")

        # -------------------------------------------------
        # 3. Import cleaned Parquet files
        # -------------------------------------------------

        print("\nImporting cleaned Parquet files...")

        con.execute("""
            CREATE OR REPLACE TABLE delivered_orders AS
            SELECT *
            FROM read_parquet(?)
        """, [str(delivered_file)])

        con.execute("""
            CREATE OR REPLACE TABLE all_clean_orders AS
            SELECT *
            FROM read_parquet(?)
        """, [str(all_orders_file)])

        print("  delivered_orders imported.")
        print("  all_clean_orders imported.")

        # -------------------------------------------------
        # 4. Import raw reference CSV files
        # -------------------------------------------------

        print("\nImporting reference CSV files...")

        csv_tables = {
            "customers": "customers.csv",
            "stores": "stores.csv",
            "riders": "riders.csv",
            "experiment_assignment": "experiment_assignment.csv",
            "cost_rider_by_hour": "cost_rider_by_hour.csv"
        }

        for table_name, file_name in csv_tables.items():

            file_path = raw_dir / file_name

            con.execute(
                f'''
                CREATE OR REPLACE TABLE "{table_name}" AS
                SELECT *
                FROM read_csv_auto(?)
                ''',
                [str(file_path)]
            )

            print(f"  {table_name} imported.")

        # -------------------------------------------------
        # 5. Validate database
        # -------------------------------------------------

        row_counts = validate_database(con)

        # -------------------------------------------------
        # 6. Commit transaction
        # -------------------------------------------------

        con.execute("COMMIT")

        print("\n" + "=" * 65)
        print("DATABASE BUILT SUCCESSFULLY")
        print("=" * 65)

        print("\nFinal database summary:")

        for table_name, count in row_counts.items():
            print(f"  {table_name:<25} {count:>12,}")

        print(f"\nDatabase location:\n{db_path}")

        print("\nAll database validations passed.")

    except Exception:

        try:
            con.execute("ROLLBACK")
        except duckdb.Error:
            pass

        raise

    finally:
        con.close()


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":
    build_duckdb()
