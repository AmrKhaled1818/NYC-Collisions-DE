"""
NYC Traffic Collision Analytics Backend
Main Flask application
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import os
import threading
import psutil
from data_loader import DataLoader
from query_engine import QueryEngine
from search_parser import SearchParser
from research_questions import ResearchQuestions
from dashboard_api import DashboardAPI
from functools import wraps
from streaming_api import StreamingAPI

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*", "methods": ["GET", "POST", "OPTIONS"], "allow_headers": ["Content-Type"]}})  # Enable CORS for frontend including streaming

# Initialize data loader
data_loader = DataLoader()
query_engine = QueryEngine(data_loader)
search_parser = SearchParser()
research_questions = ResearchQuestions(data_loader, query_engine)
dashboard_api = DashboardAPI(data_loader, query_engine)

# CRITICAL: Request queue to prevent memory overload
# Only allow 2 concurrent research requests at a time
# This prevents the OOM killer from terminating the process
request_semaphore = threading.Semaphore(2)

def with_request_limit(f):
    """Decorator to limit concurrent requests"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Acquire semaphore (blocks if 2 requests already running)
        request_semaphore.acquire()
        try:
            return f(*args, **kwargs)
        finally:
            # Always release semaphore
            request_semaphore.release()
    return decorated_function

# Load data at startup (using application context)
def load_data():
    """Connect to PostgreSQL database when server starts"""
    success = data_loader.load_data()
    if success:
        print("Connected to PostgreSQL database")
        # Re-initialize column mapper now that DB is connected
        query_engine._initialize_column_mapper()
    else:
        print("Failed to connect to database")

@app.route('/', methods=['GET'])
def root():
    """Root endpoint - redirect to health check"""
    return jsonify({
        'status': 'NYC Collisions API',
        'message': 'Backend is running. Use /health for status check.',
        'endpoints': {
            'health': '/health',
            'api': '/api/*'
        }
    })

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint with memory monitoring"""
    try:
        # Get memory info
        process = psutil.Process()
        memory_info = process.memory_info()
        memory_mb = memory_info.rss / 1024 / 1024

        # Get system memory
        system_memory = psutil.virtual_memory()
        system_memory_percent = system_memory.percent

        return jsonify({
            'status': 'healthy',
            'records_loaded': len(data_loader.df) if data_loader.df is not None else 0,
            'memory_usage_mb': round(memory_mb, 2),
            'system_memory_percent': system_memory_percent,
            'cache_size': len(research_questions._cache)
        })
    except:
        # Fallback if psutil fails
        return jsonify({
            'status': 'healthy',
            'records_loaded': len(data_loader.df) if data_loader.df is not None else 0
        })

# Filtering & Querying Endpoints
@app.route('/api/query', methods=['POST'])
def query_data():
    """
    Filter data based on provided filters
    Supports chunked streaming for large datasets (7M+ rows)
    Expected JSON body:
    {
        "filters": {
            "borough": ["Brooklyn", "Manhattan"],
            "year": [2022, 2023],
            "vehicle_type": ["Sedan"]
        },
        "chunk_size": 100000,  // Optional, default 100k
        "offset": 0  // Optional, for pagination
    }
    """
    try:
        data = request.get_json() or {}
        filters = data.get('filters', {})
        chunk_size = data.get('chunk_size', 100000)  # Default 100k rows per chunk
        offset = data.get('offset', 0)
        
        # Use chunked query for better performance with large datasets
        chunk_df, total_count = query_engine.apply_filters_chunked(
            filters, 
            chunk_size=chunk_size, 
            offset=offset
        )
        
        return jsonify({
            'success': True,
            'total_count': total_count,
            'chunk_size': len(chunk_df),
            'offset': offset,
            'has_more': (offset + len(chunk_df)) < total_count,
            'data': chunk_df.to_dict('records')
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/search', methods=['POST'])
def search_data():
    """
    Search endpoint that parses free-text and converts to filters
    Supports chunked streaming for large result sets
    Expected JSON body:
    {
        "query": "Brooklyn 2022 pedestrian crashes",
        "chunk_size": 100000,  // Optional
        "offset": 0  // Optional
    }
    """
    try:
        data = request.get_json() or {}
        query_text = data.get('query', '')
        chunk_size = data.get('chunk_size', 100000)
        offset = data.get('offset', 0)
        
        # Parse search query into filters
        filters = search_parser.parse(query_text)
        
        # Apply filters with chunking
        chunk_df, total_count = query_engine.apply_filters_chunked(
            filters,
            chunk_size=chunk_size,
            offset=offset
        )
        
        return jsonify({
            'success': True,
            'parsed_filters': filters,
            'total_count': total_count,
            'chunk_size': len(chunk_df),
            'offset': offset,
            'has_more': (offset + len(chunk_df)) < total_count,
            'data': chunk_df.to_dict('records')
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

# Research Question Endpoints - All decorated with request limiter
@app.route('/api/research/day-of-week', methods=['GET', 'POST'])
@with_request_limit
def day_of_week_analysis():
    """Hamza: Frequency and severity by day of week"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.day_of_week_analysis(filters))
    except Exception as e:
        print(f"Error in day_of_week_analysis: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing day of week data: {str(e)}'
        }), 500

# Streaming Endpoints (Server-Sent Events)
@app.route('/api/research/stream/day-of-week', methods=['POST'])
def stream_day_of_week():
    """Stream day of week analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.day_of_week_analysis, filters)

@app.route('/api/research/severity-over-years', methods=['GET', 'POST'])
@with_request_limit
def severity_over_years():
    """Hamza: Severity changes over years"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.severity_over_years(filters))
    except Exception as e:
        print(f"Error in severity_over_years: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing severity over years data: {str(e)}'
        }), 500

@app.route('/api/research/stream/severity-over-years', methods=['POST'])
def stream_severity_over_years():
    """Stream severity over years data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.severity_over_years, filters)

@app.route('/api/research/traffic-control-devices', methods=['GET', 'POST'])
@with_request_limit
def traffic_control_devices():
    """Amr: Impact of traffic control devices on collision outcomes"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.traffic_control_devices_analysis(filters))
    except Exception as e:
        print(f"Error in traffic_control_devices: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing traffic control devices data: {str(e)}'
        }), 500

@app.route('/api/research/stream/traffic-control-devices', methods=['POST'])
def stream_traffic_control_devices():
    """Stream traffic control devices analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.traffic_control_devices_analysis, filters)

@app.route('/api/research/contributing-factors', methods=['GET', 'POST'])
@with_request_limit
def contributing_factors():
    """Amr: Contributing factors impact on collision severity across vehicle types"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.contributing_factors_analysis(filters))
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error processing contributing factors data: {str(e)}'
        }), 500

@app.route('/api/research/stream/contributing-factors', methods=['POST'])
def stream_contributing_factors():
    """Stream contributing factors analysis data"""
    try:
        filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
        return StreamingAPI.stream_aggregated_data(research_questions.contributing_factors_analysis, filters)
    except Exception as e:
        return StreamingAPI.stream_aggregated_data(lambda f: {'success': False, 'message': str(e)}, filters)

@app.route('/api/research/time-of-day', methods=['GET', 'POST'])
@with_request_limit
def time_of_day():
    """Eyad Hussein: Time of day impact on collisions"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.time_of_day_analysis(filters))
    except Exception as e:
        print(f"Error in time_of_day: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing time of day data: {str(e)}'
        }), 500

@app.route('/api/research/stream/time-of-day', methods=['POST'])
def stream_time_of_day():
    """Stream time of day analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.time_of_day_analysis, filters)

@app.route('/api/research/borough-locations', methods=['GET', 'POST'])
@with_request_limit
def borough_locations():
    """Eyad Hussein: Collisions by borough/location"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.borough_locations_analysis(filters))
    except Exception as e:
        print(f"Error in borough_locations: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing borough locations data: {str(e)}'
        }), 500

@app.route('/api/research/stream/borough-locations', methods=['POST'])
def stream_borough_locations():
    """Stream borough locations analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.borough_locations_analysis, filters)

@app.route('/api/research/driver-gender', methods=['GET', 'POST'])
@with_request_limit
def driver_gender():
    """Aly Hussam: Male vs female driver collisions"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.driver_gender_analysis(filters))
    except Exception as e:
        print(f"Error in driver_gender: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing driver gender data: {str(e)}'
        }), 500

@app.route('/api/research/stream/driver-gender', methods=['POST'])
def stream_driver_gender():
    """Stream driver gender analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.driver_gender_analysis, filters)

@app.route('/api/research/vehicle-makes', methods=['GET', 'POST'])
@with_request_limit
def vehicle_makes():
    """Aly Hussam: Vehicle makes most involved in collisions"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.vehicle_makes_analysis(filters))
    except Exception as e:
        print(f"Error in vehicle_makes: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing vehicle makes data: {str(e)}'
        }), 500

@app.route('/api/research/stream/vehicle-makes', methods=['POST'])
def stream_vehicle_makes():
    """Stream vehicle makes analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.vehicle_makes_analysis, filters)

@app.route('/api/research/injury-severity-by-age', methods=['GET', 'POST'])
@with_request_limit
def injury_severity_by_age():
    """Eyad Ibrahim: Injury severity by age group and borough"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.injury_severity_by_age_analysis(filters))
    except Exception as e:
        print(f"Error in injury_severity_by_age: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing injury severity by age data: {str(e)}'
        }), 500

@app.route('/api/research/stream/injury-severity-by-age', methods=['POST'])
def stream_injury_severity_by_age():
    """Stream injury severity by age analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.injury_severity_by_age_analysis, filters)

@app.route('/api/research/vehicle-positions-roles', methods=['GET', 'POST'])
@with_request_limit
def vehicle_positions_roles():
    """Eyad Ibrahim: Vehicle positions associated with severe or fatal injuries"""
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(research_questions.vehicle_positions_roles_analysis(filters))
    except Exception as e:
        print(f"Error in vehicle_positions_roles: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing vehicle positions roles data: {str(e)}'
        }), 500

@app.route('/api/research/stream/vehicle-positions-roles', methods=['POST'])
def stream_vehicle_positions_roles():
    """Stream vehicle positions roles analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.vehicle_positions_roles_analysis, filters)

# Dashboard Data API
@app.route('/api/dashboard/charts', methods=['POST'])
def dashboard_charts():
    """
    Get data for dashboard charts
    Expected JSON body:
    {
        "chart_type": "bar|line|pie|heatmap|map",
        "filters": {...}
    }
    """
    try:
        data = request.get_json()
        chart_type = data.get('chart_type', 'bar')
        filters = data.get('filters', {})
        
        result = dashboard_api.get_chart_data(chart_type, filters)
        return jsonify(result)
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

# Get available filter options
@app.route('/api/filters/options', methods=['GET'])
def get_filter_options():
    """Get available values for each filter field"""
    try:
        return jsonify(query_engine.get_filter_options())
    except Exception as e:
        print(f"Error in get_filter_options: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Error getting filter options: {str(e)}'
        }), 500

if __name__ == '__main__':
    import sys
    import traceback
    
    # Add global exception handler to catch and log all errors
    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        print("=" * 50)
        print("UNHANDLED EXCEPTION - Backend will continue running")
        print("=" * 50)
        traceback.print_exception(exc_type, exc_value, exc_traceback)
        print("=" * 50)
    
    sys.excepthook = handle_exception
    
    # Load data before starting server
    try:
        load_data()
    except Exception as e:
        print(f"CRITICAL: Failed to load data: {str(e)}")
        print("Server will start but endpoints may not work")
    
    # Disable reloader to prevent crashes on file changes
    # Set use_reloader=False for more stability
    # Use single process to avoid memory duplication with large datasets
    try:
        app.run(
            debug=True, 
            port=5002, 
            use_reloader=False, 
            threaded=True,
            processes=1,  # Single process to avoid memory issues with 5.7M records
            host='127.0.0.1'  # Explicitly bind to localhost
        )
    except Exception as e:
        print(f"CRITICAL: Server failed to start: {str(e)}")
        traceback.print_exc()
        sys.exit(1)

