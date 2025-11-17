# NYC Traffic Collision Analytics Dashboard

A comprehensive analytics dashboard for analyzing NYC traffic collision data, featuring a Flask backend API and React frontend with advanced filtering, visualization, and research question analysis capabilities.

## 📋 Project Overview

This project provides a full-stack solution for analyzing NYC traffic collision data with:
- **Backend**: Flask API with intelligent data filtering, chunked streaming, and dynamic column mapping
- **Frontend**: React dashboard with glassmorphism UI, 3D carousel, and interactive charts
- **Dataset**: Supports large datasets (7M+ rows) with optimized performance

## 🚀 Quick Start

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Activate virtual environment:**
   ```bash
   source venv/bin/activate  # macOS/Linux
   # or
   venv\Scripts\activate     # Windows
   ```

3. **Place your dataset:**
   ```
   backend/dataset/dataset.csv
   ```

4. **Run the server:**
   ```bash
   python app.py
   ```

5. **Verify it's running:**
   ```bash
   curl http://localhost:5000/health
   ```

For detailed setup instructions, see: **[backend/HOW_TO_RUN.md](backend/HOW_TO_RUN.md)**

## 📚 Documentation

### Backend Documentation

- **[Backend README](backend/README.md)** - Complete API documentation, endpoints, and usage guide
- **[How to Run](backend/HOW_TO_RUN.md)** - Step-by-step setup and running instructions
- **[Backend Flow](backend/BACKEND_FLOW.md)** - Detailed explanation of request handling, data flow, and architecture
- **[Improvements](backend/IMPROVEMENTS.md)** - Documentation of performance optimizations (chunked streaming, dynamic column mapping)

### Frontend Documentation

- **[Frontend Specs](frontend/reference/frontend_specs.txt)** - Complete component architecture and styling specifications

## 🏗️ Project Structure

```
DEV_Project/
├── backend/
│   ├── app.py                 # Main Flask application
│   ├── data_loader.py         # CSV loading and caching
│   ├── query_engine.py        # Filtering and querying engine
│   ├── column_mapper.py       # Dynamic column name mapping
│   ├── search_parser.py       # Natural language search parser
│   ├── research_questions.py  # Research question computations
│   ├── dashboard_api.py       # Chart data generation
│   ├── dataset/               # Place your CSV file here
│   ├── README.md              # Backend API documentation
│   ├── HOW_TO_RUN.md          # Setup and running guide
│   ├── BACKEND_FLOW.md        # Architecture and flow documentation
│   └── IMPROVEMENTS.md        # Performance optimizations
│
├── frontend/
│   └── reference/
│       └── frontend_specs.txt  # Frontend component specifications
│
└── README.md                  # This file
```

## 🔑 Key Features

### Backend Features

- ✅ **Chunked Streaming** - Handles 7M+ row datasets efficiently (100k rows per chunk)
- ✅ **Dynamic Column Mapping** - Automatically discovers column names (no hardcoding)
- ✅ **Intelligent Filtering** - Supports multiple filter combinations
- ✅ **Natural Language Search** - Parse free-text queries into filters
- ✅ **Research Question Endpoints** - 10 pre-built analysis endpoints
- ✅ **Dashboard API** - Chart data for bar, line, pie, heatmap, and map visualizations

### Frontend Features (Planned)

- 🎨 Glassmorphism dark UI design
- 📊 Interactive charts (Recharts/Plotly.js)
- 🔄 3D carousel system for multiple dashboard pages
- 🔍 Advanced filtering with breadcrumb navigation
- 📱 Responsive design

## 📡 API Endpoints

### Core Endpoints

- `GET /health` - Health check and status
- `POST /api/query` - Filter and query data (with chunked streaming)
- `POST /api/search` - Natural language search
- `GET /api/filters/options` - Get available filter values

### Research Question Endpoints

- `GET/POST /api/research/day-of-week` - Day of week analysis
- `GET/POST /api/research/severity-over-years` - Yearly trends
- `GET/POST /api/research/traffic-control-devices` - Traffic control impact
- `GET/POST /api/research/weather-conditions` - Weather impact
- `GET/POST /api/research/time-of-day` - Time of day analysis
- `GET/POST /api/research/borough-locations` - Borough analysis
- `GET/POST /api/research/driver-gender` - Gender comparison
- `GET/POST /api/research/vehicle-makes` - Vehicle make analysis
- `GET/POST /api/research/injury-severity-by-age` - Age group analysis
- `GET/POST /api/research/vehicle-positions-roles` - Position/role analysis

### Dashboard Endpoints

- `POST /api/dashboard/charts` - Get chart data (bar, line, pie, heatmap, map)

For complete API documentation, see: **[backend/README.md](backend/README.md)**

## 🛠️ Technology Stack

### Backend
- **Flask** 3.1.2 - Web framework
- **Pandas** 2.3.3 - Data manipulation
- **NumPy** 2.3.5 - Numerical computing
- **Flask-CORS** 6.0.1 - Cross-origin resource sharing

### Frontend (Planned)
- **React** - UI framework
- **TypeScript** - Type safety
- **Recharts/Plotly.js** - Data visualization
- **Tailwind CSS** - Styling

## 📊 Performance Optimizations

The backend includes several performance optimizations for handling large datasets:

1. **Chunked Streaming** - Sends data in 100k row chunks instead of all at once
2. **Dynamic Column Mapping** - Intelligent pattern matching instead of hardcoded mappings
3. **In-Memory Caching** - Dataset loaded once and cached
4. **Column Mapping Cache** - Mappings cached after first discovery

For detailed information, see: **[backend/IMPROVEMENTS.md](backend/IMPROVEMENTS.md)**

## 🔍 Understanding the Backend

To understand how the backend processes requests and handles data:

- **[Backend Flow Documentation](backend/BACKEND_FLOW.md)** - Complete flow from request to response
  - Application startup sequence
  - Data loading process
  - Request handling flow
  - Filtering and querying
  - Column mapping system
  - Chunked streaming
  - Error handling

## 📝 Research Questions

The backend implements analysis for 10 research questions:

1. **Hamza**: Day of week frequency/severity, severity trends over years
2. **Amr**: Traffic control device impact, weather condition effects
3. **Eyad Hussein**: Time of day impact, borough/location analysis
4. **Aly Hussam**: Driver gender comparison, vehicle make analysis
5. **Eyad Ibrahim**: Injury severity by age group, vehicle positions/roles

Each research question has a dedicated endpoint that returns structured data for visualization.

## 🚦 Getting Started

1. **Read the setup guide**: [backend/HOW_TO_RUN.md](backend/HOW_TO_RUN.md)
2. **Understand the API**: [backend/README.md](backend/README.md)
3. **Learn the architecture**: [backend/BACKEND_FLOW.md](backend/BACKEND_FLOW.md)
4. **Explore optimizations**: [backend/IMPROVEMENTS.md](backend/IMPROVEMENTS.md)

## 📄 License

This project is for educational/research purposes.

## 🤝 Contributing

This is a project for analyzing NYC traffic collision data. Contributions and improvements are welcome!

---

**Need Help?** Check the documentation files linked above for detailed information about each component of the system.

