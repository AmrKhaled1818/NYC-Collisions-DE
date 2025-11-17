# NYC Traffic Collision Analytics Backend

Flask backend API for NYC traffic collision data analysis and visualization.

## Setup

1. Activate the virtual environment:
```bash
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows
```

2. Install dependencies (if not already installed):
```bash
pip install -r requirements.txt
```

3. Place your dataset CSV file at:
```
backend/dataset/dataset.csv
```

4. Run the server:
```bash
python app.py
```

The server will start on `http://localhost:5000`

## API Endpoints

### Health Check
- **GET** `/health` - Check server status and data load status

### Filtering & Querying

#### Query Data (Chunked Streaming)
- **POST** `/api/query`
  - Body: 
    ```json
    {
      "filters": { "borough": ["Brooklyn"], "year": [2022] },
      "chunk_size": 100000,  // Optional, default 100k rows
      "offset": 0  // Optional, for pagination
    }
    ```
  - Returns: 
    ```json
    {
      "success": true,
      "total_count": 1500000,
      "chunk_size": 100000,
      "offset": 0,
      "has_more": true,
      "data": [...]
    }
    ```
  - **Note**: For large datasets (7M+ rows), use chunked streaming by specifying `chunk_size` and `offset` for pagination

#### Search (Chunked Streaming)
- **POST** `/api/search`
  - Body: 
    ```json
    {
      "query": "Brooklyn 2022 pedestrian crashes",
      "chunk_size": 100000,  // Optional
      "offset": 0  // Optional
    }
    ```
  - Returns: Parsed filters and chunked filtered data (same format as `/api/query`)

#### Filter Options
- **GET** `/api/filters/options`
  - Returns: Available filter values for each field

### Research Question Endpoints

All research question endpoints support both GET and POST methods. POST allows passing filters in the request body.

1. **Day of Week Analysis** (Hamza)
   - **GET/POST** `/api/research/day-of-week`
   - Analyzes frequency and severity by day of week

2. **Severity Over Years** (Hamza)
   - **GET/POST** `/api/research/severity-over-years`
   - Tracks severity changes over years

3. **Traffic Control Devices** (Amr)
   - **GET/POST** `/api/research/traffic-control-devices`
   - Impact of traffic control devices on collision outcomes

4. **Weather Conditions** (Amr)
   - **GET/POST** `/api/research/weather-conditions`
   - Weather impact on collision frequency and severity

5. **Time of Day** (Eyad Hussein)
   - **GET/POST** `/api/research/time-of-day`
   - Time of day impact on collisions

6. **Borough Locations** (Eyad Hussein)
   - **GET/POST** `/api/research/borough-locations`
   - Collision frequency by borough/location

7. **Driver Gender** (Aly Hussam)
   - **GET/POST** `/api/research/driver-gender`
   - Male vs female driver collision comparison

8. **Vehicle Makes** (Aly Hussam)
   - **GET/POST** `/api/research/vehicle-makes`
   - Most frequently involved vehicle makes

9. **Injury Severity by Age** (Eyad Ibrahim)
   - **GET/POST** `/api/research/injury-severity-by-age`
   - Injury severity by age group across boroughs

10. **Vehicle Positions & Roles** (Eyad Ibrahim)
    - **GET/POST** `/api/research/vehicle-positions-roles`
    - Vehicle positions and person roles associated with severe injuries

### Dashboard API

#### Chart Data
- **POST** `/api/dashboard/charts`
  - Body: `{ "chart_type": "bar|line|pie|heatmap|map", "filters": {...} }`
  - Returns: Formatted data for chart rendering

## Filter Fields

Supported filter fields:
- `borough` - Borough name (e.g., "Brooklyn", "Manhattan")
- `year` - Year (e.g., [2022, 2023])
- `vehicle_type` - Vehicle type (e.g., "Sedan", "Truck")
- `contributing_factor` - Contributing factor
- `injury_type` - Type of injury
- `time_of_day` - Time period (e.g., "morning", "afternoon", "evening", "night")
- `driver_gender` - Driver gender (e.g., "M", "F")
- `vehicle_make` - Vehicle manufacturer
- `weather` - Weather condition
- `traffic_control` - Traffic control device type

## Data Structure

The backend expects a CSV file with columns that may include:
- Date/Time columns (for year and time analysis)
- Location columns (Borough, Latitude, Longitude)
- Vehicle columns (Type, Make, Position)
- Person columns (Age, Gender, Role)
- Injury columns (Number of Persons Injured/Killed)
- Contributing factors
- Weather conditions
- Traffic control devices

The system automatically maps common column name variations to the appropriate filters.

## Performance Optimizations

### Chunked Streaming
For large datasets (7M+ rows), the backend supports chunked streaming:
- Default chunk size: 100,000 rows
- Use `offset` parameter for pagination
- Response includes `has_more` flag to indicate if more data is available
- Example pagination flow:
  1. Request with `offset: 0` → get first 100k rows
  2. Request with `offset: 100000` → get next 100k rows
  3. Continue until `has_more: false`

### Dynamic Column Mapping
Instead of hardcoded column name mappings, the system uses intelligent pattern matching:
- **Normalization**: Column names are normalized (lowercase, spaces→underscores, special chars removed)
- **Fuzzy Matching**: Uses similarity scoring to find best column matches
- **Semantic Hints**: Uses semantic keywords to improve matching accuracy
- **Caching**: Column mappings are cached for performance
- **Automatic Discovery**: Works with any column naming convention

This eliminates the need to hardcode column name variations and automatically adapts to your dataset structure.

## Notes

- Data is loaded and cached in memory at server startup
- All endpoints return JSON responses
- CORS is enabled for frontend integration
- The system handles missing columns gracefully
- Column mappings are automatically discovered and cached
- For 7M+ row datasets, always use chunked streaming to avoid memory issues

