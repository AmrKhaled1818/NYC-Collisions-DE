"""
Simple Database Setup Script
Uses existing CSV file with PostgreSQL COPY command
"""
import psycopg2
import sys
import os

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
        print("Creating table schema...")
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS collisions CASCADE")

            # Create table - using exact column names from CSV
            cur.execute("""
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
                )
            """)
        conn.commit()
        print("✓ Table created successfully\n")

        # Load data using COPY
        csv_file = os.path.abspath('dataset/merged_data_cleaned.csv')
        print(f"Loading data from: {csv_file}")
        print("This may take a few minutes...")

        with conn.cursor() as cur:
            with open(csv_file, 'r') as f:
                # Use COPY command - skip the header row
                cur.copy_expert(
                    """COPY collisions FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL '')""",
                    f
                )

        conn.commit()
        print("✓ Data loaded successfully\n")

        # Create indexes
        print("Creating indexes for better performance...")
        with conn.cursor() as cur:
            cur.execute('CREATE INDEX idx_collision_id ON collisions("COLLISION_ID")')
            cur.execute('CREATE INDEX idx_borough ON collisions("BOROUGH")')
            cur.execute('CREATE INDEX idx_crash_date ON collisions("CRASH DATE")')
            cur.execute('CREATE INDEX idx_day_of_week ON collisions("DAY_OF_WEEK")')
            cur.execute('CREATE INDEX idx_hour_of_day ON collisions("HOUR_OF_DAY")')

        conn.commit()
        print("✓ Indexes created\n")

        # Verify
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM collisions")
            count = cur.fetchone()[0]
            print(f"✓ Final row count: {count:,}")

        conn.close()
        print("\n✅ Database setup complete!")
        print("\nYou can now start the backend server with:")
        print("  source venv/bin/activate && python app.py")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
