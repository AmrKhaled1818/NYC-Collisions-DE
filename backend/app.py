"""
NYC Traffic Collision Analytics Backend
Main Flask application
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import os
from data_loader import DataLoader
from query_engine import QueryEngine
from search_parser import SearchParser
from research_questions import ResearchQuestions
from dashboard_api import DashboardAPI
from streaming_api import StreamingAPI

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*", "methods": ["GET", "POST", "OPTIONS"], "allow_headers": ["Content-Type"]}})  # Enable CORS for frontend including streaming

# Initialize data loader
data_loader = DataLoader()
query_engine = QueryEngine(data_loader)
search_parser = SearchParser()
research_questions = ResearchQuestions(data_loader, query_engine)
dashboard_api = DashboardAPI(data_loader, query_engine)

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

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    # Get record count from database
    db = data_loader.get_db_connection()
    record_count = 0
    if db:
        try:
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) FROM collisions")
                    record_count = cur.fetchone()[0]
        except:
            pass
    
    return jsonify({
        'status': 'healthy',
        'records_loaded': record_count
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

# Research Question Endpoints (Regular JSON)
@app.route('/api/research/day-of-week', methods=['GET', 'POST'])
def day_of_week_analysis():
    """Hamza: Frequency and severity by day of week"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.day_of_week_analysis(filters))

# Streaming Endpoints (Server-Sent Events)
@app.route('/api/research/stream/day-of-week', methods=['POST'])
def stream_day_of_week():
    """Stream day of week analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.day_of_week_analysis, filters)

@app.route('/api/research/severity-over-years', methods=['GET', 'POST'])
def severity_over_years():
    """Hamza: Severity changes over years"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.severity_over_years(filters))

@app.route('/api/research/stream/severity-over-years', methods=['POST'])
def stream_severity_over_years():
    """Stream severity over years data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.severity_over_years, filters)

@app.route('/api/research/traffic-control-devices', methods=['GET', 'POST'])
def traffic_control_devices():
    """Amr: Impact of traffic control devices on collision outcomes"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.traffic_control_devices_analysis(filters))

@app.route('/api/research/stream/traffic-control-devices', methods=['POST'])
def stream_traffic_control_devices():
    """Stream traffic control devices analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.traffic_control_devices_analysis, filters)

@app.route('/api/research/contributing-factors', methods=['GET', 'POST'])
def contributing_factors():
    """Amr: Contributing factors impact on collision severity across vehicle types"""
    try:
        filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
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
def time_of_day():
    """Eyad Hussein: Time of day impact on collisions"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.time_of_day_analysis(filters))

@app.route('/api/research/stream/time-of-day', methods=['POST'])
def stream_time_of_day():
    """Stream time of day analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.time_of_day_analysis, filters)

@app.route('/api/research/borough-locations', methods=['GET', 'POST'])
def borough_locations():
    """Eyad Hussein: Collisions by borough/location"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.borough_locations_analysis(filters))

@app.route('/api/research/stream/borough-locations', methods=['POST'])
def stream_borough_locations():
    """Stream borough locations analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.borough_locations_analysis, filters)

@app.route('/api/research/driver-gender', methods=['GET', 'POST'])
def driver_gender():
    """Aly Hussam: Male vs female driver collisions"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.driver_gender_analysis(filters))

@app.route('/api/research/stream/driver-gender', methods=['POST'])
def stream_driver_gender():
    """Stream driver gender analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.driver_gender_analysis, filters)

@app.route('/api/research/vehicle-makes', methods=['GET', 'POST'])
def vehicle_makes():
    """Aly Hussam: Vehicle makes most involved in collisions"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.vehicle_makes_analysis(filters))

@app.route('/api/research/stream/vehicle-makes', methods=['POST'])
def stream_vehicle_makes():
    """Stream vehicle makes analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.vehicle_makes_analysis, filters)

@app.route('/api/research/injury-severity-by-age', methods=['GET', 'POST'])
def injury_severity_by_age():
    """Eyad Ibrahim: Injury severity by age group and borough"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.injury_severity_by_age_analysis(filters))

@app.route('/api/research/stream/injury-severity-by-age', methods=['POST'])
def stream_injury_severity_by_age():
    """Stream injury severity by age analysis data"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return StreamingAPI.stream_aggregated_data(research_questions.injury_severity_by_age_analysis, filters)

@app.route('/api/research/vehicle-positions-roles', methods=['GET', 'POST'])
def vehicle_positions_roles():
    """Eyad Ibrahim: Vehicle positions associated with severe or fatal injuries"""
    filters = request.get_json().get('filters', {}) if request.method == 'POST' else {}
    return jsonify(research_questions.vehicle_positions_roles_analysis(filters))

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
    return jsonify(query_engine.get_filter_options())

if __name__ == '__main__':
    # Load data before starting server
    load_data()
    app.run(debug=True, port=5002)

