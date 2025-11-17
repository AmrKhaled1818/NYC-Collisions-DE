# Backend Flow Documentation

Complete explanation of the NYC Traffic Collision Analytics Backend architecture and request flow.

## Table of Contents

1. [Application Startup](#application-startup)
2. [Data Loading Flow](#data-loading-flow)
3. [Request Handling Flow](#request-handling-flow)
4. [Filtering & Querying Flow](#filtering--querying-flow)
5. [Column Mapping System](#column-mapping-system)
6. [Chunked Streaming Flow](#chunked-streaming-flow)
7. [Research Questions Flow](#research-questions-flow)
8. [Dashboard API Flow](#dashboard-api-flow)
9. [Error Handling](#error-handling)
10. [Response Formatting](#response-formatting)

---

## Application Startup

### 1. Initialization Phase

```
app.py (Main Entry Point)
│
├── Flask app creation
│   └── CORS enabled for frontend access
│
├── Module initialization (in order):
│   ├── DataLoader()          → Empty, ready to load data
│   ├── QueryEngine()          → Initialized with DataLoader reference
│   │   └── ColumnMapper()    → Created when data is loaded
│   ├── SearchParser()         → Ready to parse queries
│   ├── ResearchQuestions()   → Initialized with DataLoader & QueryEngine
│   └── DashboardAPI()        → Initialized with DataLoader & QueryEngine
│
└── load_data() called
    └── Loads CSV from backend/dataset/dataset.csv
```

### 2. Data Loading Sequence

```
load_data()
│
└── DataLoader.load_data(csv_path)
    │
    ├── Check if file exists
    │   └── If not: Error logged, df remains None
    │
    ├── pd.read_csv(csv_path, low_memory=False)
    │   └── Loads entire CSV into memory
    │
    ├── Store in self.df (working copy)
    ├── Store in self.original_df (backup)
    │
    └── _preprocess_data()
        │
        ├── Convert date columns to datetime
        │   └── Extract YEAR if not present
        │
        ├── Standardize column names (strip whitespace)
        │
        └── Fill NaN values in key columns
            └── Replace with 'Unknown' for categorical columns
```

### 3. Column Mapper Initialization

```
QueryEngine._initialize_column_mapper()
│
└── ColumnMapper(list(df.columns))
    │
    ├── Store available_columns
    ├── Create normalized_columns dictionary
    │   └── Key: original column name
    │   └── Value: normalized version (lowercase, underscores)
    │
    └── Initialize empty _column_cache
```

**Example Normalization:**
- "Vehicle Type" → "vehicle_type"
- "CRASH DATE" → "crash_date"
- "BOROUGH" → "borough"

---

## Request Handling Flow

### General Request Flow

```
HTTP Request → Flask Router
│
├── Route matching
│   └── Matches URL pattern to handler function
│
├── Request parsing
│   ├── GET: Query parameters
│   └── POST: JSON body (request.get_json())
│
├── Handler function execution
│   ├── Extract parameters (filters, chunk_size, offset, etc.)
│   ├── Call appropriate service module
│   └── Process response
│
└── Response formatting
    └── jsonify() → JSON response
```

### Endpoint Categories

1. **Health Check**: `/health` - Simple status check
2. **Query Endpoints**: `/api/query`, `/api/search` - Data filtering
3. **Research Endpoints**: `/api/research/*` - Analysis queries
4. **Dashboard Endpoints**: `/api/dashboard/charts` - Chart data
5. **Metadata Endpoints**: `/api/filters/options` - Available filters

### Health Check Endpoint Details

The `/health` endpoint is a simple monitoring endpoint used to verify that the backend server is running and operational.

**Purpose:**
- Verify server is up and responding
- Check if data has been loaded successfully
- Monitor application status (useful for deployment/CI/CD)
- Quick diagnostic tool

**Endpoint:**
```
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "records_loaded": 7000000
}
```

**Response Fields:**
- `status`: Always returns `"healthy"` if server is running
- `records_loaded`: Number of records in the loaded dataset (0 if data not loaded)

**Use Cases:**
1. **Deployment Monitoring**: Check if server started successfully after deployment
2. **Load Balancer Health Checks**: Verify server is ready to accept requests
3. **CI/CD Pipelines**: Automated health verification
4. **Frontend Initialization**: Frontend can check if backend is ready before making API calls
5. **Debugging**: Quick check to see if data loaded correctly

**Example Usage:**
```bash
# Simple curl request
curl http://localhost:5000/health

# Response
{
  "status": "healthy",
  "records_loaded": 7000000
}
```

**Error Scenarios:**
- If server is down: Connection refused/timeout
- If data not loaded: `records_loaded: 0` (but status still "healthy")
- If server error: Returns 500 error (not "healthy" status)

---

## Filtering & Querying Flow

### Query Endpoint Flow (`/api/query`)

```
POST /api/query
│
├── Extract request data
│   ├── filters: Dict[str, Any]
│   ├── chunk_size: int (default: 100000)
│   └── offset: int (default: 0)
│
├── QueryEngine.apply_filters_chunked(filters, chunk_size, offset)
│   │
│   ├── Step 1: Apply all filters
│   │   └── QueryEngine.apply_filters(filters)
│   │       │
│   │       ├── Get full dataset: data_loader.get_data()
│   │       │
│   │       ├── For each filter in filters:
│   │       │   │
│   │       │   ├── Map filter key to column
│   │       │   │   └── QueryEngine._map_filter_to_column(filter_key)
│   │       │   │       │
│   │       │   │       └── ColumnMapper.map_filter_to_column(filter_key)
│   │       │   │           │
│   │       │   │           ├── Check cache first
│   │       │   │           ├── Try exact match
│   │       │   │           ├── Try normalized match
│   │       │   │           ├── Try partial match
│   │       │   │           ├── Try semantic matching
│   │       │   │           └── Try fuzzy matching (similarity > 0.6)
│   │       │   │
│   │       │   └── Apply filter based on value type:
│   │       │       ├── List: df[column].isin(values)  [OR condition]
│   │       │       ├── Dict: Range filter (min/max)
│   │       │       └── Single: df[column] == value
│   │       │
│   │       └── Return filtered DataFrame
│   │
│   ├── Step 2: Calculate total count
│   │   └── total_count = len(filtered_df)
│   │
│   └── Step 3: Extract chunk
│       ├── end_index = min(offset + chunk_size, total_count)
│       └── chunk_df = filtered_df.iloc[offset:end_index]
│
└── Format response
    ├── Convert chunk to dict: chunk_df.to_dict('records')
    └── Return JSON with metadata
```

### Search Endpoint Flow (`/api/search`)

```
POST /api/search
│
├── Extract query text
│
├── SearchParser.parse(query_text)
│   │
│   ├── Normalize query (lowercase)
│   │
│   ├── Extract patterns:
│   │   ├── Years: Regex \b(19|20)\d{2}\b
│   │   ├── Boroughs: Pattern matching
│   │   ├── Time periods: "morning", "afternoon", etc.
│   │   ├── Injury types: "pedestrian", "cyclist", etc.
│   │   ├── Vehicle types: "car", "truck", etc.
│   │   ├── Weather: "rain", "snow", etc.
│   │   └── Gender: "male", "female"
│   │
│   └── Return filters dictionary
│
└── Apply filters (same as /api/query)
    └── Use QueryEngine.apply_filters_chunked()
```

---

## Column Mapping System

### Column Mapper Flow

```
ColumnMapper.find_column(filter_key, semantic_hints)
│
├── Check cache (_column_cache)
│   └── If found: Return cached result
│
├── Normalize filter key
│   └── "Vehicle Type" → "vehicle_type"
│
├── Matching Strategy (in order):
│   │
│   ├── 1. Direct Exact Match (case-insensitive)
│   │   └── "borough" matches "BOROUGH" or "Borough"
│   │
│   ├── 2. Normalized Exact Match
│   │   └── "vehicle_type" matches "Vehicle Type" (normalized)
│   │
│   ├── 3. Partial Match (contains)
│   │   └── "borough" matches "Location Borough" or "Borough Name"
│   │
│   ├── 4. Semantic Matching (if hints provided)
│   │   ├── Use semantic hints: ["location", "area", "district"]
│   │   ├── Check if hints appear in column names
│   │   └── Calculate similarity score
│   │
│   └── 5. Fuzzy Matching (last resort)
│       ├── Calculate similarity for all columns
│       └── Return best match if score > 0.6
│
└── Cache result and return
```

### Semantic Hints System

```
get_semantic_hints(filter_key)
│
└── Returns relevant keywords:
    │
    ├── "borough" → ["borough", "location", "area", "district"]
    ├── "vehicle_type" → ["vehicle type", "vehicle", "type", "veh type"]
    ├── "year" → ["year", "date", "crash year", "collision year"]
    └── etc.
```

**Example Matching:**
```
Filter: "vehicle_type"
Hints: ["vehicle type", "vehicle", "type", "veh type"]

Available columns:
- "VEHICLE TYPE" → Matches (normalized exact)
- "Vehicle Type Code" → Matches (partial + semantic)
- "Type of Vehicle" → Matches (semantic)
- "VehType" → Matches (fuzzy)
```

---

## Chunked Streaming Flow

### Why Chunked Streaming?

**Problem:**
- 7 million rows × ~1KB per row = ~7GB of data
- Sending all at once causes:
  - Memory overflow
  - Slow response times
  - Browser crashes
  - Poor UX

**Solution:**
- Send 100k rows per chunk
- Client paginates through chunks
- Server only processes one chunk at a time

### Chunked Request Flow

```
Client Request (offset: 0, chunk_size: 100000)
│
├── Server applies filters to full dataset
│   └── Creates filtered DataFrame (may be 2M rows)
│
├── Server extracts chunk
│   ├── start = offset (0)
│   ├── end = min(offset + chunk_size, total_count)
│   └── chunk = df.iloc[start:end]
│
└── Response includes:
    ├── data: Chunk (100k rows)
    ├── total_count: Total filtered rows (2M)
    ├── chunk_size: Actual chunk size (100k)
    ├── offset: Current offset (0)
    └── has_more: (offset + chunk_size) < total_count
```

### Client Pagination Flow

```
Initial Request:
{
  "filters": {...},
  "offset": 0,
  "chunk_size": 100000
}

Response:
{
  "total_count": 2000000,
  "chunk_size": 100000,
  "offset": 0,
  "has_more": true,
  "data": [...]  // 100k rows
}

Next Request:
{
  "filters": {...},  // Same filters!
  "offset": 100000,  // Increment by chunk_size
  "chunk_size": 100000
}

Continue until has_more: false
```

### Memory Optimization

```
Full Dataset (7M rows)
│
├── Loaded once at startup → Cached in memory
│
└── Filtering creates view (not copy)
    │
    └── Chunking extracts slice
        └── Only chunk converted to dict/JSON
            └── Sent to client
```

**Memory Usage:**
- Full dataset: ~7GB (loaded once)
- Filtered dataset: Variable (depends on filters)
- Chunk: ~100MB (only this is serialized)

---

## Research Questions Flow

### Research Endpoint Flow

```
GET/POST /api/research/{question-name}
│
├── Extract filters (if POST)
│
├── ResearchQuestions.{method}(filters)
│   │
│   ├── Get filtered data
│   │   └── QueryEngine.apply_filters(filters)
│   │
│   ├── Find required columns
│   │   └── Use ColumnMapper for dynamic discovery
│   │
│   ├── Perform analysis
│   │   ├── Group by relevant dimensions
│   │   ├── Aggregate metrics (sum, count, mean)
│   │   └── Calculate derived metrics (rates, percentages)
│   │
│   └── Format results
│       └── Return structured data for charts
│
└── Return JSON response
```

### Example: Day of Week Analysis

```
day_of_week_analysis(filters)
│
├── Apply filters → Get filtered DataFrame
│
├── Find day column
│   ├── Try: "DAY OF WEEK", "Day of Week", etc.
│   └── If not found: Extract from date column
│
├── Group by day of week
│   └── Aggregate:
│       ├── NUMBER OF PERSONS INJURED: sum
│       ├── NUMBER OF PERSONS KILLED: sum
│       └── Count: total_collisions
│
├── Sort by day order
│   └── Monday → Sunday
│
└── Return:
    {
      "success": true,
      "data": [
        {"day": "Monday", "total_collisions": 1000, ...},
        {"day": "Tuesday", "total_collisions": 950, ...},
        ...
      ]
    }
```

---

## Dashboard API Flow

### Dashboard Chart Endpoint

```
POST /api/dashboard/charts
│
├── Extract chart_type and filters
│
├── DashboardAPI.get_chart_data(chart_type, filters)
│   │
│   ├── Apply filters
│   │   └── QueryEngine.apply_filters(filters)
│   │
│   ├── Route by chart_type:
│   │   │
│   │   ├── "bar" → _get_bar_chart_data()
│   │   │   ├── Group by borough (or other dimension)
│   │   │   ├── Aggregate metrics
│   │   │   └── Format for bar chart
│   │   │
│   │   ├── "line" → _get_line_chart_data()
│   │   │   ├── Group by time (year/month)
│   │   │   ├── Calculate trends
│   │   │   └── Format for line chart
│   │   │
│   │   ├── "pie" → _get_pie_chart_data()
│   │   │   ├── Count by category
│   │   │   └── Format for pie chart
│   │   │
│   │   ├── "heatmap" → _get_heatmap_data()
│   │   │   ├── Group by two dimensions
│   │   │   └── Format for heatmap
│   │   │
│   │   └── "map" → _get_map_data()
│   │       ├── Extract lat/lon if available
│   │       └── Format for map visualization
│   │
│   └── Return formatted data
│
└── Return JSON response
```

---

## Error Handling

### Error Handling Flow

```
Request Processing
│
├── Try block
│   └── Execute handler logic
│
├── Exception occurs
│   │
│   ├── FileNotFoundError
│   │   └── Dataset not found
│   │
│   ├── KeyError
│   │   └── Missing filter/parameter
│   │
│   ├── ValueError
│   │   └── Invalid data type/conversion
│   │
│   ├── AttributeError
│   │   └── Column not found
│   │
│   └── Generic Exception
│       └── Unexpected error
│
└── Catch block
    └── Return error response:
        {
          "success": false,
          "error": str(exception)
        }
        Status: 400 (Bad Request)
```

### Graceful Degradation

```
Column Mapping
│
├── Column not found
│   └── Skip filter (don't break)
│
├── Filter has no matches
│   └── Return empty result (not error)
│
└── Missing optional data
    └── Return partial results
```

---

## Response Formatting

### Standard Response Structure

```json
{
  "success": true,
  "data": [...],
  "metadata": {
    "total_count": 1000000,
    "chunk_size": 100000,
    "offset": 0,
    "has_more": true
  }
}
```

### Query Response

```json
{
  "success": true,
  "total_count": 2000000,
  "chunk_size": 100000,
  "offset": 0,
  "has_more": true,
  "data": [
    {
      "BOROUGH": "BROOKLYN",
      "YEAR": 2022,
      "NUMBER OF PERSONS INJURED": 5,
      ...
    },
    ...
  ]
}
```

### Research Question Response

```json
{
  "success": true,
  "data": [
    {
      "day": "Monday",
      "total_collisions": 1000,
      "total_injured": 500,
      "total_killed": 2
    },
    ...
  ]
}
```

### Error Response

```json
{
  "success": false,
  "error": "Column 'BOROUGH' not found in dataset"
}
```

---

## Data Flow Diagram

```
┌─────────────┐
│   Client    │
│  (Frontend) │
└──────┬──────┘
       │ HTTP Request
       │ (JSON)
       ▼
┌─────────────────────────────────────┐
│         Flask App (app.py)          │
│  ┌───────────────────────────────┐  │
│  │   Route Handler               │  │
│  │   - Extract parameters        │  │
│  │   - Validate input            │  │
│  └───────┬───────────────────────┘  │
│          │                           │
│          ▼                           │
│  ┌───────────────────────────────┐  │
│  │   Service Module              │  │
│  │   - QueryEngine               │  │
│  │   - ResearchQuestions         │  │
│  │   - DashboardAPI              │  │
│  └───────┬───────────────────────┘  │
│          │                           │
│          ▼                           │
│  ┌───────────────────────────────┐  │
│  │   ColumnMapper                │  │
│  │   - Map filter → column       │  │
│  │   - Cache mappings            │  │
│  └───────┬───────────────────────┘  │
│          │                           │
│          ▼                           │
│  ┌───────────────────────────────┐  │
│  │   DataLoader                  │  │
│  │   - Access cached DataFrame   │  │
│  └───────┬───────────────────────┘  │
└──────────┼──────────────────────────┘
           │
           ▼
┌──────────────────────────────┐
│   In-Memory DataFrame        │
│   (7M rows, cached)          │
└──────────────────────────────┘
```

---

## Performance Considerations

### Caching Strategy

1. **Data Caching**
   - Full dataset loaded once at startup
   - Stored in `DataLoader.df`
   - No re-reading from disk

2. **Column Mapping Cache**
   - Mappings cached in `ColumnMapper._column_cache`
   - O(1) lookup after first discovery
   - Persists for lifetime of application

3. **Filtered Results**
   - Not cached (too variable)
   - Re-computed on each request
   - Chunked to limit memory

### Memory Management

```
Startup:
├── Load CSV: ~7GB (one-time)
└── Create ColumnMapper: ~few MB

Request:
├── Filter: Creates view (minimal memory)
├── Chunk: Extracts slice (~100MB)
└── Serialize: Only chunk to JSON (~100MB)

Total Memory:
├── Base: ~7GB (dataset)
└── Per Request: ~100MB (chunk)
```

### Optimization Tips

1. **Use chunked streaming** for any query that might return >100k rows
2. **Apply filters first** before chunking (reduces chunk size)
3. **Cache column mappings** (already implemented)
4. **Limit filter options** to top 100 values (prevents huge dropdowns)
5. **Use aggregation** for research questions (don't return raw data)

---

## Summary

The backend follows a clean, modular architecture:

1. **Startup**: Loads data once, initializes all modules
2. **Request**: Routes to appropriate handler
3. **Processing**: Uses dynamic column mapping, applies filters, chunks results
4. **Response**: Returns JSON with metadata

Key features:
- ✅ Dynamic column mapping (no hardcoding)
- ✅ Chunked streaming (handles 7M+ rows)
- ✅ Intelligent filtering (multiple strategies)
- ✅ Error handling (graceful degradation)
- ✅ Performance optimized (caching, chunking)

This architecture scales to handle large datasets while maintaining flexibility and performance.

