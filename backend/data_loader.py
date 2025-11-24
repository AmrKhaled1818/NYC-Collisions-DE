import os
import pandas as pd
import psycopg2

from db_connection import DBConnection


class DataLoader:
    """
    Loads data either from Neon PostgreSQL (preferred) or from the local parquet file as a fallback.
    Also exposes:
      - self.df        → a pandas DataFrame sample (for DF mode)
      - self.mode      → "postgres" or "parquet"
      - self.columns   → list of column names
      - get_db_connection() → returns DBConnection wrapper (for SQL queries)
    """

    def __init__(self):
        self.df: pd.DataFrame | None = None
        self.mode: str | None = None
        self.columns: list[str] | None = None
        self._db_wrapper: DBConnection | None = None

    # -------------------------------------------------
    # Public API
    # -------------------------------------------------
    def load_data(self) -> bool:
        """
        Try to load from Neon (DATABASE_URL). If that fails, fall back to parquet.
        Returns True if data is loaded successfully into self.df.
        """
        database_url = os.getenv("DATABASE_URL")

        # 1) Try Neon PostgreSQL
        if database_url:
            print("DATABASE_URL detected → Using Neon PostgreSQL")

            try:
                # Initialize DB wrapper (used by QueryEngine and others)
                self._db_wrapper = DBConnection()

                # Get a one-off connection for reading all data from Neon
                with self._db_wrapper.get_connection() as conn:
                    print("Loading all rows from Neon database...")

                    # First, check how many rows we have using cursor
                    try:
                        cur = conn.cursor()
                        cur.execute("SELECT COUNT(*) FROM collisions")
                        total_rows = cur.fetchone()[0]
                        cur.close()
                        print(f"Total rows in database: {total_rows:,}")
                    except Exception as count_error:
                        print(f"Warning: Could not get row count: {count_error}")
                        total_rows = "unknown"

                    # Load all rows (no LIMIT)
                    # Warning about SQLAlchemy can be ignored; psycopg2 connection works fine.
                    print("Fetching data... (this may take a moment)")
                    df = pd.read_sql("SELECT * FROM collisions", conn)

                    # Verify we got all the data
                    print(f"✓ Successfully loaded {len(df):,} rows into memory")

                self.df = df
                self.columns = list(df.columns)
                self.mode = "postgres"

                # Show memory usage
                memory_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
                print(f"✓ DataFrame memory usage: {memory_mb:.2f} MB")

            except Exception as e:
                print(f"✗ Failed to load from Neon: {e}")
                import traceback
                traceback.print_exc()
                print("→ Falling back to Parquet mode")

        # 2) Fallback to parquet
        if self.df is None:
            # Use __file__ to get the directory of this script, then construct path to dataset
            # This works both locally and in Docker
            script_dir = os.path.dirname(os.path.abspath(__file__))
            parquet_path = os.path.join(script_dir, "dataset", "all_merged.parquet")
            print(f"Loading data from {parquet_path} ...")

            try:
                df = pd.read_parquet(parquet_path)
                self.df = df
                self.columns = list(df.columns)
                self.mode = "parquet"

                print("✓ DATAFRAME MODE: Parquet dataset loaded successfully.")
                print(f"✓ Total rows: {len(self.df):,}")
                return True
            except Exception as e:
                print(f"ERROR: Could not load Parquet file → {e}")
                return False

        return True

    def get_db_connection(self):
        """
        Return DBConnection wrapper if we are in postgres mode, else None.
        QueryEngine knows how to work with this wrapper.
        """
        if self.mode == "postgres" and self._db_wrapper is not None:
            return self._db_wrapper
        return None

    def get_column_names(self):
        """Return column names for QueryEngine / ColumnMapper."""
        return self.columns if self.columns is not None else []
