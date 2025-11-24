"""
Add more rows to existing Neon database without duplicates
Incremental upload to reach target total row count
"""
import os
import psycopg2
from psycopg2.extras import execute_values
import pandas as pd
import csv
from tqdm import tqdm

DB_URL = os.getenv("DATABASE_URL")

# Use dynamic path construction
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(SCRIPT_DIR, "dataset", "all_merged.csv")
TEMP_CSV = os.path.join(SCRIPT_DIR, "dataset", "collisions_incremental.csv")

TARGET_TOTAL_ROWS = 900000  # Total rows you want in database
BATCH_SIZE = 10000  # Process in batches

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

PG_COLUMNS = [
    "collision_id", "person_id", "crash_datetime", "crash_date", "crash_time",
    "crash_month_year", "hour_of_day", "borough", "zip_code", "on_street_name",
    "cross_street_name", "latitude", "longitude", "person_age", "person_sex",
    "person_injury", "ped_role", "bodily_injury", "safety_equipment",
    "emotional_status", "ejection", "position_in_vehicle", "person_type",
    "contributing_factor_v1", "contributing_factor_v2", "vehicle_type_code1",
    "vehicle_type_code2", "vehicle_id", "number_persons_injured",
    "number_persons_killed", "number_ped_injured", "number_ped_killed",
    "number_cyclist_injured", "number_cyclist_killed", "number_motorist_injured",
    "number_motorist_killed", "day_of_week", "time_bucket", "location", "complaint"
]

def convert_value(value):
    """Convert pandas value to Python native type for PostgreSQL"""
    if pd.isna(value):
        return None
    if isinstance(value, pd.Period):
        return str(value)
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    try:
        converted = value.item() if hasattr(value, 'item') else value
        if isinstance(converted, pd.Period):
            return str(converted)
        return converted
    except:
        return str(value) if value is not None else None

def main():
    if not DB_URL:
        raise Exception("DATABASE_URL is not set! Please export DATABASE_URL='your_neon_url'")

    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"CSV file not found at: {CSV_PATH}")

    print("=" * 70)
    print("INCREMENTAL DATA UPLOAD TO NEON")
    print("=" * 70)

    # Connect to database
    print("\n1. Connecting to Neon database...")
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    print("   ✓ Connected")

    # Check current state
    print("\n2. Checking current database state...")
    cur.execute("SELECT COUNT(*) FROM collisions")
    current_rows = cur.fetchone()[0]
    print(f"   Current rows in database: {current_rows:,}")

    cur.execute("SELECT COUNT(DISTINCT collision_id) FROM collisions")
    current_unique = cur.fetchone()[0]
    print(f"   Unique collision_ids: {current_unique:,}")

    # Calculate rows needed
    rows_needed = TARGET_TOTAL_ROWS - current_rows
    if rows_needed <= 0:
        print(f"\n✓ Database already has {current_rows:,} rows (target: {TARGET_TOTAL_ROWS:,})")
        print("   No additional rows needed!")
        cur.close()
        conn.close()
        return

    print(f"\n   Target total rows: {TARGET_TOTAL_ROWS:,}")
    print(f"   Rows to add: {rows_needed:,}")

    # Estimate storage size
    bytes_per_row = 1802.81  # From our analysis
    estimated_mb = (TARGET_TOTAL_ROWS * bytes_per_row * 1.5) / (1024 * 1024)
    estimated_gb = estimated_mb / 1024

    print(f"\n⚠  STORAGE WARNING:")
    print(f"   Estimated total size: {estimated_mb:.2f} MB ({estimated_gb:.2f} GB)")

    if estimated_mb > 500:
        print(f"   ⚠  This exceeds Neon free tier (0.5 GB) limit!")
        print(f"   ⚠  Make sure you have upgraded your Neon plan!")
        response = input("\n   Continue anyway? (yes/no): ")
        if response.lower() != 'yes':
            print("   Cancelled.")
            cur.close()
            conn.close()
            return

    # Get existing collision_id + person_id combinations to avoid duplicates
    print("\n3. Fetching existing collision IDs (this may take a moment)...")
    cur.execute("SELECT collision_id, person_id FROM collisions")
    existing_keys = set((row[0], row[1]) for row in cur.fetchall())
    print(f"   ✓ Found {len(existing_keys):,} existing (collision_id, person_id) pairs")

    # Load CSV in chunks and filter
    print(f"\n4. Loading CSV and filtering duplicates...")
    print(f"   Reading from: {CSV_PATH}")

    # We'll read the CSV, skip existing rows, and collect rows_needed new rows
    new_rows = []
    rows_processed = 0
    chunk_size = 50000

    print(f"   Processing CSV in chunks of {chunk_size:,}...")

    # Use an iterator to read CSV in chunks
    csv_iterator = pd.read_csv(CSV_PATH, chunksize=chunk_size, low_memory=False)

    with tqdm(total=rows_needed, desc="   Collecting new rows", unit="rows") as pbar:
        for chunk_df in csv_iterator:
            if len(new_rows) >= rows_needed:
                break

            # Rename columns
            chunk_df = chunk_df.rename(columns=COLUMN_MAPPING)

            # Filter out rows that already exist
            for _, row in chunk_df.iterrows():
                if len(new_rows) >= rows_needed:
                    break

                collision_id = row.get('collision_id')
                person_id = row.get('person_id')

                # Skip if this combination already exists
                if (collision_id, person_id) in existing_keys:
                    continue

                new_rows.append(row)
                pbar.update(1)

            rows_processed += len(chunk_df)

    print(f"\n   ✓ Collected {len(new_rows):,} new unique rows")

    if len(new_rows) == 0:
        print("   No new rows to add!")
        cur.close()
        conn.close()
        return

    # Convert to DataFrame
    df_new = pd.DataFrame(new_rows)

    # Remove duplicates within the new data
    initial_count = len(df_new)
    df_new = df_new.drop_duplicates(subset=['collision_id', 'person_id'], keep='first')
    removed = initial_count - len(df_new)
    if removed > 0:
        print(f"   Removed {removed:,} internal duplicates")

    # Keep only the columns we need
    df_new = df_new[PG_COLUMNS]

    print(f"\n5. Preparing data for upload...")
    print(f"   Final row count: {len(df_new):,}")

    # Sanitize data (replace commas in text fields)
    df_new.replace({',': ';'}, regex=False, inplace=True)

    # Save to temporary CSV
    print(f"   Saving to temporary CSV...")
    df_new.to_csv(TEMP_CSV, index=False, quoting=csv.QUOTE_ALL)
    print(f"   ✓ Saved to: {TEMP_CSV}")

    # Upload using COPY (fastest method)
    print(f"\n6. Uploading to Neon database...")
    print(f"   Using PostgreSQL COPY command for fast upload...")

    with open(TEMP_CSV, "r") as f:
        cur.copy_expert(
            f"""
            COPY collisions ({','.join(PG_COLUMNS)})
            FROM STDIN
            WITH CSV HEADER
            QUOTE '\"'
            ESCAPE '\"'
            NULL ''
            """,
            f
        )

    conn.commit()
    print("   ✓ Upload complete!")

    # Verify final state
    print(f"\n7. Verifying upload...")
    cur.execute("SELECT COUNT(*) FROM collisions")
    final_rows = cur.fetchone()[0]

    cur.execute("SELECT COUNT(DISTINCT collision_id) FROM collisions")
    final_unique = cur.fetchone()[0]

    # Get actual database size
    cur.execute("SELECT pg_size_pretty(pg_total_relation_size('collisions'))")
    table_size = cur.fetchone()[0]

    print("\n" + "=" * 70)
    print("UPLOAD COMPLETE!")
    print("=" * 70)
    print(f"Previous rows:        {current_rows:,}")
    print(f"Rows added:           {final_rows - current_rows:,}")
    print(f"Total rows now:       {final_rows:,}")
    print(f"Unique collisions:    {final_unique:,}")
    print(f"Table size:           {table_size}")
    print("=" * 70)

    # Clean up temporary file
    if os.path.exists(TEMP_CSV):
        os.remove(TEMP_CSV)
        print(f"\n✓ Cleaned up temporary file")

    cur.close()
    conn.close()

if __name__ == "__main__":
    main()
