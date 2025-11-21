# PostgreSQL Setup Guide

## Overview
The NYC Collisions backend has been configured to use PostgreSQL for efficient querying of 5.7M collision records.

## Prerequisites
- PostgreSQL installed and running
- Python virtual environment in `backend/venv/`
- CSV data file at `backend/dataset/merged_data_cleaned.csv`

## Initial Setup (Already Completed)

### 1. Install PostgreSQL
```bash
sudo apt install postgresql postgresql-contrib
```

### 2. Create PostgreSQL User and Database
```bash
sudo -u postgres createuser -s amrkhaled
sudo -u postgres createdb -O amrkhaled collisions_db
```

### 3. Load Data into Database
```bash
cd backend
source venv/bin/activate
python3 setup_db_fixed.py
```

This script:
- Drops and recreates the `collisions` table with lowercase column names
- Loads 5.7M rows from CSV using PostgreSQL COPY command (fast!)
- Creates indexes for better query performance
- Takes ~2-3 minutes to complete

## Starting the Backend

### Option 1: Using the start script
```bash
cd backend
./start_backend.sh
```

### Option 2: Manual start
```bash
cd backend
source venv/bin/activate
python app.py
```

The backend will:
- Connect to PostgreSQL database
- Start Flask server on http://127.0.0.1:5002
- Log "Connected to PostgreSQL database" if successful

## Testing the Backend

### Health Check
```bash
curl http://127.0.0.1:5002/health
```

### Test Research Endpoint
```bash
curl -X POST http://localhost:5002/api/research/day-of-week \
  -H "Content-Type: application/json" \
  -d '{"filters": {}}'
```

## Database Schema

The `collisions` table has 44 columns with lowercase names:
- `collision_id` (BIGINT, indexed)
- `borough` (TEXT, indexed)
- `crash_date` (TEXT, indexed)
- `day_of_week` (TEXT, indexed)
- `hour_of_day` (BIGINT, indexed)
- `number_persons_injured` (BIGINT)
- `number_persons_killed` (BIGINT)
- And 37 more columns...

## Performance

- Database size: 5,757,039 rows
- Query performance: < 1 second for most aggregations
- Memory usage: ~120 MB (vs ~2GB if loading all data into memory)

## Troubleshooting

### Database Connection Error
If you see "connection to server at localhost port 5432 failed":

1. Check PostgreSQL is running:
   ```bash
   systemctl is-active postgresql
   ```

2. If not running, start it:
   ```bash
   sudo systemctl start postgresql
   ```

### Database Not Found
If endpoints return "No data available":

1. Verify database exists:
   ```bash
   psql -d collisions_db -c "SELECT COUNT(*) FROM collisions"
   ```

2. If error, recreate database:
   ```bash
   python3 setup_db_fixed.py
   ```

### Permission Denied
If you get permission errors:

1. Make sure your user has access:
   ```bash
   psql -d collisions_db -c "SELECT 1"
   ```

2. If fails, recreate the user:
   ```bash
   sudo -u postgres createuser -s $USER
   ```

## Files

- `setup_db_fixed.py` - Main database setup script (recommended)
- `setup_db_simple.py` - Alternative setup (keeps uppercase column names)
- `setup_database_fast.py` - Old version (don't use)
- `db_connection.py` - Database connection manager
- `data_loader.py` - Data loading interface
- `query_engine.py` - SQL query builder
- `research_questions.py` - Research question implementations

## Notes

- The backend uses **peer authentication** for PostgreSQL (no password needed)
- Column names in database are **lowercase with underscores** to match the code expectations
- Data is queried **on-demand** from PostgreSQL, not loaded into memory
- All research endpoints use **SQL aggregation** for performance
