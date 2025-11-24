import os
import psycopg2
import pandas as pd
import csv

DB_URL = os.getenv("DATABASE_URL")

# Use dynamic path construction to work both locally and in Docker
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(SCRIPT_DIR, "dataset", "all_merged.csv")
TEMP_CSV = os.path.join(SCRIPT_DIR, "dataset", "collisions_clean_900k.csv")
TARGET_ROWS = 900000  # WARNING: 900k rows ≈ 2.3 GB (requires Neon paid plan)

# Column mapping from original → schema
COLUMN_MAPPING = {
    "COLLISION_ID": "collision_id",
    "PERSON_ID": "person_id",
    "CRASH_DATETIME": "crash_datetime",
    "CRASH DATE": "crash_date",
    "CRASH TIME": "crash_time",
    "CRASH_MONTH_YEAR": "crash_month_year",
    "HOUR_OF_DAY": "hour_of_day",
    "BOROUGH": "borough",
    "ZIP CODE": "zip_code",
    "ON STREET NAME": "on_street_name",
    "CROSS STREET NAME": "cross_street_name",
    "LATITUDE": "latitude",
    "LONGITUDE": "longitude",
    "PERSON_AGE": "person_age",
    "PERSON_SEX": "person_sex",
    "PERSON_INJURY": "person_injury",
    "PED_ROLE": "ped_role",
    "BODILY_INJURY": "bodily_injury",
    "SAFETY_EQUIPMENT": "safety_equipment",
    "EMOTIONAL_STATUS": "emotional_status",
    "EJECTION": "ejection",
    "POSITION_IN_VEHICLE": "position_in_vehicle",
    "PERSON_TYPE": "person_type",
    "CONTRIBUTING FACTOR VEHICLE 1": "contributing_factor_v1",
    "CONTRIBUTING FACTOR VEHICLE 2": "contributing_factor_v2",
    "VEHICLE TYPE CODE 1": "vehicle_type_code1",
    "VEHICLE TYPE CODE 2": "vehicle_type_code2",
    "VEHICLE_ID": "vehicle_id",
    "NUMBER OF PERSONS INJURED": "number_persons_injured",
    "NUMBER OF PERSONS KILLED": "number_persons_killed",
    "NUMBER OF PEDESTRIANS INJURED": "number_ped_injured",
    "NUMBER OF PEDESTRIANS KILLED": "number_ped_killed",
    "NUMBER OF CYCLIST INJURED": "number_cyclist_injured",
    "NUMBER OF CYCLIST KILLED": "number_cyclist_killed",
    "NUMBER OF MOTORIST INJURED": "number_motorist_injured",
    "NUMBER OF MOTORIST KILLED": "number_motorist_killed",
    "DAY_OF_WEEK": "day_of_week",
    "TIME_BUCKET": "time_bucket",
    "LOCATION": "location",
    "COMPLAINT": "complaint"
}

def main():
    if not DB_URL:
        raise Exception("DATABASE_URL is not set!")

    print("Connecting to Neon…")
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()

    print("Dropping old table…")
    cur.execute("DROP TABLE IF EXISTS collisions;")

    print("Creating new table with primary key…")
    cur.execute("""
        CREATE TABLE collisions (
            collision_id BIGINT NOT NULL,
            person_id TEXT NOT NULL,
            crash_datetime TIMESTAMP,
            crash_date DATE,
            crash_time TIME,
            crash_month_year TEXT,
            hour_of_day SMALLINT,
            borough TEXT,
            zip_code TEXT,
            on_street_name TEXT,
            cross_street_name TEXT,
            latitude DOUBLE PRECISION,
            longitude DOUBLE PRECISION,
            person_age SMALLINT,
            person_sex TEXT,
            person_injury TEXT,
            ped_role TEXT,
            bodily_injury TEXT,
            safety_equipment TEXT,
            emotional_status TEXT,
            ejection TEXT,
            position_in_vehicle TEXT,
            person_type TEXT,
            contributing_factor_v1 TEXT,
            contributing_factor_v2 TEXT,
            vehicle_type_code1 TEXT,
            vehicle_type_code2 TEXT,
            vehicle_id BIGINT,
            number_persons_injured SMALLINT,
            number_persons_killed SMALLINT,
            number_ped_injured SMALLINT,
            number_ped_killed SMALLINT,
            number_cyclist_injured SMALLINT,
            number_cyclist_killed SMALLINT,
            number_motorist_injured SMALLINT,
            number_motorist_killed SMALLINT,
            day_of_week TEXT,
            time_bucket TEXT,
            location TEXT,
            complaint TEXT,
            PRIMARY KEY (collision_id, person_id)
        );
    """)
    conn.commit()

    print(f"Reading first {TARGET_ROWS:,} rows from CSV…")
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"CSV file not found at: {CSV_PATH}")

    # Estimate storage size
    bytes_per_row = 1802.81  # From our analysis
    estimated_mb = (TARGET_ROWS * bytes_per_row * 1.5) / (1024 * 1024)
    estimated_gb = estimated_mb / 1024
    print(f"⚠  Estimated database size: {estimated_mb:.2f} MB ({estimated_gb:.2f} GB)")

    if estimated_mb > 500:
        print(f"⚠  WARNING: This exceeds Neon free tier (0.5 GB) limit!")
        print(f"⚠  Make sure you have a Neon paid plan!")
        response = input("Continue anyway? (yes/no): ")
        if response.lower() != 'yes':
            print("Cancelled.")
            cur.close()
            conn.close()
            return

    df = pd.read_csv(CSV_PATH, low_memory=False).head(TARGET_ROWS)

    # Rename columns to match DB schema
    df = df.rename(columns=COLUMN_MAPPING)

    # Keep only mapped columns
    df = df[list(COLUMN_MAPPING.values())]

    # Remove duplicates based on collision_id and person_id
    initial_count = len(df)
    df = df.drop_duplicates(subset=['collision_id', 'person_id'], keep='first')
    removed_count = initial_count - len(df)
    if removed_count > 0:
        print(f"Removed {removed_count:,} duplicate rows")
    print(f"Unique rows to load: {len(df):,}")

    print("Checking for extra commas & fixing quoting…")
    df.replace({',': ';'}, regex=False, inplace=True)

    print("Saving cleaned CSV with QUOTES (to avoid COPY errors)…")
    df.to_csv(TEMP_CSV, index=False, quoting=csv.QUOTE_ALL)

    print(f"✓ Clean CSV saved: {TEMP_CSV}")

    print("COPY-ing into Neon (fast, safe)…")
    with open(TEMP_CSV, "r") as f:
        cur.copy_expert(
            """
            COPY collisions 
            FROM STDIN 
            WITH CSV HEADER 
            QUOTE '\"' 
            ESCAPE '\"' 
            NULL ''
            """,
            f
        )

    conn.commit()

    # Verify the data was loaded
    cur.execute("SELECT COUNT(*) FROM collisions")
    actual_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(DISTINCT collision_id) FROM collisions")
    unique_collisions = cur.fetchone()[0]

    print(f"✓ DONE — Loaded {actual_count:,} rows successfully!")
    print(f"  Unique collision_ids: {unique_collisions:,}")

    # Create index for better query performance
    print("Creating index on crash_date for better performance…")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_crash_date ON collisions(crash_date)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_borough ON collisions(borough)")
    conn.commit()
    print("✓ Indexes created")

    cur.close()
    conn.close()

if __name__ == "__main__":
    main()
