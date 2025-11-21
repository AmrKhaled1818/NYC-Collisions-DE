# How to Run the Backend Application

Step-by-step guide to set up and run the NYC Traffic Collision Analytics Backend.

## Prerequisites

- Python 3.8 or higher
- Virtual environment (already created in `backend/venv/`)
- Dataset Parquet file (place in `backend/dataset/all_merged.parquet`)

## Quick Start

### Step 1: Navigate to Backend Directory

```bash
cd backend
```

### Step 2: Activate Virtual Environment

**On macOS/Linux:**
```bash
source venv/bin/activate
```

**On Windows:**
```bash
venv\Scripts\activate
```

You should see `(venv)` in your terminal prompt, indicating the virtual environment is active.

### Step 3: Install Dependencies (if needed)

The virtual environment already has packages installed, but if you need to reinstall:

```bash
pip install -r requirements.txt
```

This will install:
- Flask 3.1.2
- flask-cors 6.0.1
- pandas 2.3.3
- numpy 2.3.5

### Step 4: Prepare Dataset

Place your Parquet dataset file at:
```
backend/dataset/all_merged.parquet
```

**Important:** The dataset should be a Parquet file with traffic collision data. The backend will automatically detect column names and map them to filters. The file `all_merged.parquet` should already exist in the dataset directory.

### Step 5: Run the Application

```bash
python app.py
```

You should see output like:
```
Data loaded: 7000000 records
 * Serving Flask app 'app'
 * Debug mode: on
WARNING: This is a development server. Do not use it in a production deployment.
 * Running on http://127.0.0.1:5002
Press CTRL+C to quit
```

### Step 6: Verify Server is Running

Open a new terminal and test the health endpoint:

```bash
curl http://localhost:5002/health
```

Or open in your browser:
```
http://localhost:5002/health
```

Expected response:
```json
{
  "status": "healthy",
  "records_loaded": 7000000
}
```

## Complete Example

```bash
# 1. Navigate to backend
cd /Users/alihossam/Desktop/DEV_Project/backend

# 2. Activate virtual environment
source venv/bin/activate

# 3. Run the app
python app.py
```

## Running in Production Mode

For production, use a production WSGI server like Gunicorn:

```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Troubleshooting

### Issue: "Module not found" errors

**Solution:** Make sure the virtual environment is activated and dependencies are installed:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Issue: "Dataset not found"

**Solution:** Ensure your Parquet file is at `backend/dataset/all_merged.parquet`:
```bash
ls backend/dataset/all_merged.parquet
```

### Issue: Port 5000 already in use

**Solution:** Change the port in `app.py`:
```python
app.run(debug=True, port=5001)  # Use different port
```

Or kill the process using port 5000:
```bash
# Find process
lsof -ti:5000

# Kill process
kill -9 $(lsof -ti:5000)
```

### Issue: "Data loaded: 0 records"

**Solution:** 
- Check if CSV file exists and is readable
- Verify CSV file format is correct
- Check console for error messages

### Issue: Memory errors with large datasets

**Solution:** The backend uses chunked streaming by default. For very large datasets (10M+ rows), you may need to:
- Increase system memory
- Use chunked queries (already implemented)
- Consider using a database instead of in-memory storage

## Testing the API

Once the server is running, you can test endpoints:

### Health Check
```bash
curl http://localhost:5002/health
```

### Query Data
```bash
curl -X POST http://localhost:5002/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "filters": {
      "borough": ["BROOKLYN"],
      "year": [2022]
    },
    "chunk_size": 100000,
    "offset": 0
  }'
```

### Get Filter Options
```bash
curl http://localhost:5002/api/filters/options
```

### Research Question
```bash
curl http://localhost:5002/api/research/day-of-week
```

## Development Mode

The app runs in debug mode by default (`debug=True`), which provides:
- Automatic reloading on code changes
- Detailed error messages
- Interactive debugger

**Note:** Debug mode should NOT be used in production.

## Stopping the Server

Press `CTRL+C` in the terminal where the server is running.

## Environment Variables (Optional)

You can customize the server using environment variables:

```bash
# Set port
export FLASK_PORT=5000

# Set dataset path
export DATASET_PATH=backend/dataset/all_merged.parquet

# Run
python app.py
```

## Next Steps

1. ✅ Server is running on `http://localhost:5002`
2. ✅ Test the health endpoint
3. ✅ Try querying data with filters
4. ✅ Start the frontend (see frontend/README.md)

## API Documentation

See `README.md` for complete API documentation and endpoint details.

