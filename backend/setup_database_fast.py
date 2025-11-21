"""
Fast Database Setup Script
Creates the collisions table and loads data using PostgreSQL COPY command
"""
import pandas as pd
import psycopg2
import os
import sys

def create_table(conn):
    """Create the collisions table with proper schema"""
    print("Creating table schema...")

    # Drop table if exists
    with conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS collisions CASCADE")

    create_table_sql = """
    CREATE TABLE collisions (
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
    """

    with conn.cursor() as cur:
        cur.execute(create_table_sql)
    conn.commit()
    print("✓ Table created successfully")

def load_data_fast(conn, parquet_file, csv_file):
    """Load data using PostgreSQL COPY command (fastest method)"""
    print(f"\nStep 1: Converting Parquet to CSV...")

    # Read parquet and write to CSV
    df = pd.read_parquet(parquet_file, engine='pyarrow')
    print(f"✓ Loaded {len(df):,} rows from Parquet")

    # Write to CSV for COPY command
    df.to_csv(csv_file, index=False, header=True)
    print(f"✓ Wrote CSV file: {csv_file}")

    print(f"\nStep 2: Loading data into PostgreSQL using COPY...")

    # Use COPY command for fast bulk loading
    with conn.cursor() as cur:
        with open(csv_file, 'r') as f:
            # Skip header
            next(f)
            # Use COPY FROM for bulk insert (fastest method)
            cur.copy_from(f, 'collisions', sep=',', null='')

    conn.commit()
    print(f"✓ Data loaded successfully")

    # Clean up CSV file
    os.remove(csv_file)
    print(f"✓ Cleaned up temporary CSV file")

def create_indexes(conn):
    """Create indexes for better query performance"""
    print("\nCreating indexes...")

    indexes = [
        'CREATE INDEX IF NOT EXISTS idx_collision_id ON collisions("COLLISION_ID")',
        'CREATE INDEX IF NOT EXISTS idx_borough ON collisions("BOROUGH")',
        'CREATE INDEX IF NOT EXISTS idx_crash_date ON collisions("CRASH DATE")',
        'CREATE INDEX IF NOT EXISTS idx_day_of_week ON collisions("DAY_OF_WEEK")',
        'CREATE INDEX IF NOT EXISTS idx_hour_of_day ON collisions("HOUR_OF_DAY")',
        'CREATE INDEX IF NOT EXISTS idx_person_type ON collisions("PERSON_TYPE")',
        'CREATE INDEX IF NOT EXISTS idx_vehicle_type_1 ON collisions("VEHICLE TYPE CODE 1")',
    ]

    with conn.cursor() as cur:
        for idx_sql in indexes:
            cur.execute(idx_sql)

    conn.commit()
    print(f"✓ Created {len(indexes)} indexes")

def main():
    """Main setup function"""
    try:
        # Connect to database
        conn = psycopg2.connect(
            dbname='collisions_db',
            user='amrkhaled'
        )
        conn.set_session(autocommit=False)

        print("✓ Connected to PostgreSQL\n")

        # Create table
        create_table(conn)

        # Load data
        parquet_file = 'dataset/all_merged.parquet'
        csv_file = 'dataset/temp_collisions.csv'
        load_data_fast(conn, parquet_file, csv_file)

        # Create indexes
        create_indexes(conn)

        # Verify data
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM collisions")
            count = cur.fetchone()[0]
            print(f"\n✓ Final row count: {count:,}")

        conn.close()
        print("\n✓ Database setup complete!")
        print("\nYou can now start the backend server!")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
