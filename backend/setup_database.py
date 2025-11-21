"""
Database Setup Script
Creates the collisions table and loads data from Parquet file
"""
import pandas as pd
import psycopg2
from psycopg2 import sql
from tqdm import tqdm
import sys

def create_table(conn):
    """Create the collisions table with proper schema"""
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS collisions (
        "Unnamed: 0.1_crash" BIGINT,
        "Unnamed: 0_crash" BIGINT,
        "CRASH DATE" TEXT,
        "CRASH TIME" TEXT,
        "BOROUGH" TEXT,
        "ZIP CODE" TEXT,
        "LATITUDE" DOUBLE PRECISION,
        "LONGITUDE" DOUBLE PRECISION,
        "LOCATION" TEXT,
        "ON STREET NAME" TEXT,
        "CROSS STREET NAME" TEXT,
        "NUMBER OF PERSONS INJURED" BIGINT,
        "NUMBER OF PERSONS KILLED" BIGINT,
        "NUMBER OF PEDESTRIANS INJURED" BIGINT,
        "NUMBER OF PEDESTRIANS KILLED" BIGINT,
        "NUMBER OF CYCLIST INJURED" BIGINT,
        "NUMBER OF CYCLIST KILLED" BIGINT,
        "NUMBER OF MOTORIST INJURED" BIGINT,
        "NUMBER OF MOTORIST KILLED" BIGINT,
        "CONTRIBUTING FACTOR VEHICLE 1" TEXT,
        "CONTRIBUTING FACTOR VEHICLE 2" TEXT,
        "COLLISION_ID" BIGINT,
        "VEHICLE TYPE CODE 1" TEXT,
        "VEHICLE TYPE CODE 2" TEXT,
        "CRASH DATETIME_crash" TEXT,
        "CRASH_MONTH_YEAR" TEXT,
        "DAY_OF_WEEK" TEXT,
        "HOUR_OF_DAY" BIGINT,
        "TIME_BUCKET" TEXT,
        "Unnamed: 0.1_person" DOUBLE PRECISION,
        "PERSON_ID" TEXT,
        "PERSON_TYPE" TEXT,
        "PERSON_INJURY" TEXT,
        "VEHICLE_ID" BIGINT,
        "PERSON_AGE" BIGINT,
        "EJECTION" TEXT,
        "EMOTIONAL_STATUS" TEXT,
        "BODILY_INJURY" TEXT,
        "POSITION_IN_VEHICLE" TEXT,
        "SAFETY_EQUIPMENT" TEXT,
        "COMPLAINT" TEXT,
        "PED_ROLE" TEXT,
        "PERSON_SEX" TEXT,
        "CRASH_DATETIME" TEXT
    );

    CREATE INDEX IF NOT EXISTS idx_collision_id ON collisions("COLLISION_ID");
    CREATE INDEX IF NOT EXISTS idx_borough ON collisions("BOROUGH");
    CREATE INDEX IF NOT EXISTS idx_crash_date ON collisions("CRASH DATE");
    CREATE INDEX IF NOT EXISTS idx_day_of_week ON collisions("DAY_OF_WEEK");
    """

    with conn.cursor() as cur:
        cur.execute(create_table_sql)
    conn.commit()
    print("✓ Table created successfully")

def load_data(conn, parquet_file):
    """Load data from Parquet file into PostgreSQL"""
    print(f"Loading data from {parquet_file}...")

    # Read parquet file
    df = pd.read_parquet(parquet_file, engine='pyarrow')
    print(f"✓ Loaded {len(df):,} rows from Parquet file")

    # Check if table already has data
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM collisions")
        existing_count = cur.fetchone()[0]

    if existing_count > 0:
        print(f"⚠ Table already contains {existing_count:,} rows")
        response = input("Do you want to delete and reload? (yes/no): ")
        if response.lower() == 'yes':
            with conn.cursor() as cur:
                cur.execute("TRUNCATE TABLE collisions")
            conn.commit()
            print("✓ Table truncated")
        else:
            print("Skipping data load")
            return

    # Load data in chunks for better memory management
    chunk_size = 50000
    total_rows = len(df)

    print(f"Loading {total_rows:,} rows in chunks of {chunk_size:,}...")

    for i in tqdm(range(0, total_rows, chunk_size), desc="Loading chunks"):
        chunk = df.iloc[i:i+chunk_size]

        # Use to_sql with SQLAlchemy connection string (peer authentication)
        from sqlalchemy import create_engine
        engine = create_engine('postgresql:///collisions_db')

        chunk.to_sql(
            'collisions',
            engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=1000
        )

    print(f"✓ Successfully loaded {total_rows:,} rows into PostgreSQL")

def main():
    """Main setup function"""
    try:
        # Connect to database (use peer authentication - no host specified)
        conn = psycopg2.connect(
            dbname='collisions_db',
            user='amrkhaled'
        )

        print("✓ Connected to PostgreSQL")

        # Create table
        create_table(conn)

        # Load data
        parquet_file = 'dataset/all_merged.parquet'
        load_data(conn, parquet_file)

        # Verify data
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM collisions")
            count = cur.fetchone()[0]
            print(f"\n✓ Final row count: {count:,}")

        conn.close()
        print("\n✓ Database setup complete!")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
