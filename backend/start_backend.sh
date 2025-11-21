#!/bin/bash
# Start Backend Server Script
# This script starts the Flask backend server

cd "$(dirname "$0")"

echo "Starting NYC Collisions Backend Server..."
echo "=========================================="

# Activate virtual environment
source venv/bin/activate

# Check if PostgreSQL is running
if ! systemctl is-active --quiet postgresql; then
    echo "ERROR: PostgreSQL is not running"
    echo "Please start PostgreSQL: sudo systemctl start postgresql"
    exit 1
fi

# Check if database exists
if ! psql -d collisions_db -c "SELECT 1" &>/dev/null; then
    echo "ERROR: Database 'collisions_db' not found or not accessible"
    echo "Please run: python3 setup_db_fixed.py"
    exit 1
fi

# Kill any existing backend process
pkill -f "python.*app.py" 2>/dev/null

# Start the server
echo "Starting Flask server on port 5002..."
python app.py

