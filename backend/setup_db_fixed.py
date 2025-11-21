"""
Database Setup Script with Column Name Mapping
Maps CSV columns to lowercase database column names that match the backend code
"""
import pandas as pd
import psycopg2
import sys
import os

# Column mapping: CSV column name -> PostgreSQL column name (lowercase, no spaces)
COLUMN_MAPPING = {
    "Unnamed: 0.1_crash": "unnamed_0_1_crash",
    "Unnamed: 0_crash": "unnamed_0_crash",
    "CRASH DATE": "crash_date",
    "CRASH TIME": "crash_time",
    "BOROUGH": "borough",
    "ZIP CODE": "zip_code",
    "LATITUDE": "latitude",
    "LONGITUDE": "longitude",
    "LOCATION": "location",
    "ON STREET NAME": "on_street_name",
    "CROSS STREET NAME": "cross_street_name",
    "NUMBER OF PERSONS INJURED": "number_persons_injured",
    "NUMBER OF PERSONS KILLED": "number_persons_killed",
    "NUMBER OF PEDESTRIANS INJURED": "number_ped_injured",
    "NUMBER OF PEDESTRIANS KILLED": "number_ped_killed",
    "NUMBER OF CYCLIST INJURED": "number_cyclist_injured",
    "NUMBER OF CYCLIST KILLED": "number_cyclist_killed",
    "NUMBER OF MOTORIST INJURED": "number_motorist_injured",
    "NUMBER OF MOTORIST KILLED": "number_motorist_killed",
    "CONTRIBUTING FACTOR VEHICLE 1": "contributing_factor_v1",
    "CONTRIBUTING FACTOR VEHICLE 2": "contributing_factor_v2",
    "COLLISION_ID": "collision_id",
    "VEHICLE TYPE CODE 1": "vehicle_type_code1",
    "VEHICLE TYPE CODE 2": "vehicle_type_code2",
    "CRASH DATETIME_crash": "crash_datetime_crash",
    "CRASH_MONTH_YEAR": "crash_month_year",
    "DAY_OF_WEEK": "day_of_week",
    "HOUR_OF_DAY": "hour_of_day",
    "TIME_BUCKET": "time_bucket",
    "Unnamed: 0.1_person": "unnamed_0_1_person",
    "PERSON_ID": "person_id",
    "PERSON_TYPE": "person_type",
    "PERSON_INJURY": "person_injury",
    "VEHICLE_ID": "vehicle_id",
    "PERSON_AGE": "person_age",
    "EJECTION": "ejection",
    "EMOTIONAL_STATUS": "emotional_status",
    "BODILY_INJURY": "bodily_injury",
    "POSITION_IN_VEHICLE": "position_in_vehicle",
    "SAFETY_EQUIPMENT": "safety_equipment",
    "COMPLAINT": "complaint",
    "PED_ROLE": "ped_role",
    "PERSON_SEX": "person_sex",
    "CRASH_DATETIME": "crash_datetime"
}

def main():
    """Main setup function"""
    try:
        # Connect to database
        conn = psycopg2.connect(
            dbname='collisions_db',
            user='amrkhaled'
        )

        print("✓ Connected to PostgreSQL\n")

        # Drop and recreate table
        print("Creating table with lowercase column names...")
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS collisions CASCADE")

            # Create table with lowercase column names
            cur.execute("""
                CREATE TABLE collisions (
                    unnamed_0_1_crash BIGINT,
                    unnamed_0_crash BIGINT,
                    crash_date TEXT,
                    crash_time TEXT,
                    borough TEXT,
                    zip_code TEXT,
                    latitude DOUBLE PRECISION,
                    longitude DOUBLE PRECISION,
                    location TEXT,
                    on_street_name TEXT,
                    cross_street_name TEXT,
                    number_persons_injured BIGINT,
                    number_persons_killed BIGINT,
                    number_ped_injured BIGINT,
                    number_ped_killed BIGINT,
                    number_cyclist_injured BIGINT,
                    number_cyclist_killed BIGINT,
                    number_motorist_injured BIGINT,
                    number_motorist_killed BIGINT,
                    contributing_factor_v1 TEXT,
                    contributing_factor_v2 TEXT,
                    collision_id BIGINT,
                    vehicle_type_code1 TEXT,
                    vehicle_type_code2 TEXT,
                    crash_datetime_crash TEXT,
                    crash_month_year TEXT,
                    day_of_week TEXT,
                    hour_of_day BIGINT,
                    time_bucket TEXT,
                    unnamed_0_1_person DOUBLE PRECISION,
                    person_id TEXT,
                    person_type TEXT,
                    person_injury TEXT,
                    vehicle_id BIGINT,
                    person_age BIGINT,
                    ejection TEXT,
                    emotional_status TEXT,
                    bodily_injury TEXT,
                    position_in_vehicle TEXT,
                    safety_equipment TEXT,
                    complaint TEXT,
                    ped_role TEXT,
                    person_sex TEXT,
                    crash_datetime TEXT
                )
            """)
        conn.commit()
        print("✓ Table created successfully\n")

        # Load CSV and transform column names
        csv_file = os.path.abspath('dataset/merged_data_cleaned.csv')
        print(f"Loading and transforming data from: {csv_file}")

        # Read CSV
        print("Reading CSV file...")
        df = pd.read_csv(csv_file)
        print(f"✓ Loaded {len(df):,} rows")

        # Rename columns
        print("Renaming columns to lowercase...")
        df = df.rename(columns=COLUMN_MAPPING)

        # Write to temporary CSV with new column names
        temp_csv = 'dataset/temp_collisions_lowercase.csv'
        df.to_csv(temp_csv, index=False, header=True)
        print(f"✓ Created temporary CSV with lowercase columns\n")

        # Load using COPY
        print("Loading data into PostgreSQL...")
        with conn.cursor() as cur:
            with open(temp_csv, 'r') as f:
                cur.copy_expert(
                    """COPY collisions FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL '')""",
                    f
                )

        conn.commit()
        print("✓ Data loaded successfully\n")

        # Clean up temp file
        os.remove(temp_csv)

        # Create indexes
        print("Creating indexes for better performance...")
        with conn.cursor() as cur:
            cur.execute('CREATE INDEX idx_collision_id ON collisions(collision_id)')
            cur.execute('CREATE INDEX idx_borough ON collisions(borough)')
            cur.execute('CREATE INDEX idx_crash_date ON collisions(crash_date)')
            cur.execute('CREATE INDEX idx_day_of_week ON collisions(day_of_week)')
            cur.execute('CREATE INDEX idx_hour_of_day ON collisions(hour_of_day)')

        conn.commit()
        print("✓ Indexes created\n")

        # Verify
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM collisions")
            count = cur.fetchone()[0]
            print(f"✓ Final row count: {count:,}")

            # Show a sample row to verify columns
            cur.execute("SELECT * FROM collisions LIMIT 1")
            print(f"\n✓ Sample column names: {[desc[0] for desc in cur.description][:5]}...")

        conn.close()
        print("\n✅ Database setup complete!")
        print("\nPlease restart the backend server:")
        print("  pkill -f 'python.*app.py' && source venv/bin/activate && python app.py")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
