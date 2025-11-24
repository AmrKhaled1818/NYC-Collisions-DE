"""
Load Parquet data into PostgreSQL database
Maps parquet column names to PostgreSQL schema
"""
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from tqdm import tqdm
import os
from datetime import datetime
import time

PARQUET_PATH = "dataset/all_merged.parquet"
BATCH_SIZE = 10000  # Smaller batches to avoid connection timeouts
INSERT_PAGE_SIZE = 5000  # Smaller page size for execute_values

# Column mapping from parquet to PostgreSQL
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

# PostgreSQL column order (matching table schema)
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
    # Handle Period objects (convert to string)
    if isinstance(value, pd.Period):
        return str(value)
    # Handle datetime/date objects
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.to_pydatetime() if isinstance(value, pd.Timestamp) else value
    # Convert pandas types to Python types
    if isinstance(value, (int, float, str, bool)):
        return value
    # Try to convert to Python native type
    try:
        converted = value.item() if hasattr(value, 'item') else value
        # Check if it's still a Period after item()
        if isinstance(converted, pd.Period):
            return str(converted)
        return converted
    except:
        return str(value) if value is not None else None

def map_dataframe_to_pg_format(df_batch):
    """Map a pandas DataFrame batch to PostgreSQL format"""
    rows = []
    # Rename columns according to mapping
    rename_dict = {pq_col: pg_col for pq_col, pg_col in COLUMN_MAPPING.items() if pq_col in df_batch.columns}
    df_renamed = df_batch.rename(columns=rename_dict)
    
    # Select columns in PG order, filling missing with None
    for _, row in df_renamed.iterrows():
        pg_row = []
        for col in PG_COLUMNS:
            value = row.get(col, None) if col in row.index else None
            pg_row.append(convert_value(value))
        rows.append(tuple(pg_row))
    
    return rows

def main():
    # Check if parquet file exists
    if not os.path.exists(PARQUET_PATH):
        print(f"Error: Parquet file not found at {PARQUET_PATH}")
        return
    
    # Connect to PostgreSQL using DATABASE_URL
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("Error: DATABASE_URL environment variable not set")
        print("Please set DATABASE_URL to your Neon database connection string")
        return
    
    def get_connection():
        """Get a new database connection with keepalive settings"""
        conn = psycopg2.connect(
            database_url,
            keepalives=1,
            keepalives_idle=30,
            keepalives_interval=10,
            keepalives_count=5
        )
        return conn
    
    try:
        conn = get_connection()
        cur = conn.cursor()
        print(f"Connected to PostgreSQL database at {database_url.split('@')[1] if '@' in database_url else 'Neon'}")
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return
    
    # Load parquet file in chunks
    print(f"Loading parquet file: {PARQUET_PATH}")
    
    # Read parquet file to get total rows (using pyarrow for metadata)
    import pyarrow.parquet as pq
    parquet_file = pq.ParquetFile(PARQUET_PATH)
    total_rows = parquet_file.metadata.num_rows
    print(f"Total rows to import: {total_rows:,}")
    
    # Prepare insert statement for execute_values
    # execute_values expects VALUES (%s) format
    insert_sql = f"INSERT INTO collisions ({','.join(PG_COLUMNS)}) VALUES %s"
    
    # Process in streaming batches
    rows_imported = 0
    
    print("Starting import...")
    # Read parquet file in chunks using pyarrow
    with tqdm(total=total_rows, unit="rows") as pbar:
        for batch in parquet_file.iter_batches(batch_size=BATCH_SIZE):
            # Convert pyarrow batch to pandas DataFrame
            df_batch = batch.to_pandas()
            
            if df_batch.empty:
                break
            
            # Map batch to PostgreSQL format
            rows = map_dataframe_to_pg_format(df_batch)
            
            if rows:
                max_retries = 3
                retry_count = 0
                success = False
                
                while retry_count < max_retries and not success:
                    try:
                        # Check if connection is still alive
                        try:
                            cur.execute("SELECT 1")
                        except:
                            # Reconnect if connection is lost
                            print(f"\nReconnecting to database (attempt {retry_count + 1})...")
                            try:
                                cur.close()
                                conn.close()
                            except:
                                pass
                            conn = get_connection()
                            cur = conn.cursor()
                        
                        # Insert in smaller chunks to avoid timeouts
                        for i in range(0, len(rows), INSERT_PAGE_SIZE):
                            chunk = rows[i:i + INSERT_PAGE_SIZE]
                            execute_values(cur, insert_sql, chunk, page_size=INSERT_PAGE_SIZE)
                            conn.commit()
                        
                        rows_imported += len(rows)
                        pbar.update(len(rows))
                        success = True
                        
                    except (psycopg2.OperationalError, psycopg2.InterfaceError) as e:
                        retry_count += 1
                        if retry_count < max_retries:
                            print(f"\nConnection error (attempt {retry_count}/{max_retries}): {e}")
                            print("Retrying in 5 seconds...")
                            import time
                            time.sleep(5)
                            # Reconnect
                            try:
                                cur.close()
                                conn.close()
                            except:
                                pass
                            conn = get_connection()
                            cur = conn.cursor()
                        else:
                            print(f"\nError inserting batch after {max_retries} retries: {e}")
                            if rows:
                                print(f"Sample row (first 5 values): {rows[0][:5]}")
                            raise
                    except Exception as e:
                        print(f"\nError inserting batch: {e}")
                        if rows:
                            print(f"Sample row (first 5 values): {rows[0][:5]}")
                        conn.rollback()
                        raise
            else:
                break
    
    cur.close()
    conn.close()
    
    print(f"\nDONE! Imported {rows_imported:,} rows successfully.")

if __name__ == "__main__":
    main()

