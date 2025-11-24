"""
NYC Traffic Collision Analytics Backend
Main Flask application
"""

from flask import Flask, jsonify, request, send_from_directory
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

# CORS for frontend
CORS(app, resources={
    r"/api/*": {
        "origins": "*",
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type"]
    }
})

# -------------------------------
# INITIALIZE CORE COMPONENTS
# -------------------------------
data_loader = DataLoader()              # now loads parquet instead of DB
query_engine = QueryEngine(data_loader)
search_parser = SearchParser()
research_questions = ResearchQuestions(data_loader, query_engine)
dashboard_api = DashboardAPI(data_loader, query_engine)

# Limit concurrent requests (important for large pandas operations)
request_semaphore = threading.Semaphore(2)

def with_request_limit(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        request_semaphore.acquire()
        try:
            return f(*args, **kwargs)
        finally:
            request_semaphore.release()
    return wrapper


# -------------------------------
# LOAD DATA AT STARTUP
# -------------------------------
def load_data():
    """Load dataset from Neon or parquet file at startup."""
    try:
        success = data_loader.load_data()

        if success:
            mode_name = "NEON PostgreSQL" if data_loader.mode == "postgres" else "Parquet"
            print(f"✓ {mode_name} MODE: Dataset loaded successfully.")
            print(f"✓ Total rows: {len(data_loader.df):,}")

            # Show memory usage
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            print(f"✓ Process memory usage: {memory_mb:.2f} MB")

            query_engine._initialize_column_mapper()
        else:
            print("✗ Failed to load dataset. API will run but responses may fail.")
    except MemoryError:
        print("✗ MEMORY ERROR: Not enough RAM to load all rows")
        print("→ Try reducing row count or upgrading server memory")
    except Exception as e:
        print(f"✗ Error loading data: {e}")
        import traceback
        traceback.print_exc()


# -------------------------------
# BASIC ENDPOINTS
# -------------------------------
@app.route('/', methods=['GET'])
def root():
    return jsonify({
        'status': 'NYC Collisions API',
        'message': 'Backend running. Use /health for status.'
    })

@app.route('/health', methods=['GET'])
def health_check():
    try:
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        system_memory = psutil.virtual_memory().percent

        return jsonify({
            'status': 'healthy',
            'records_loaded': len(data_loader.df) if data_loader.df is not None else 0,
            'memory_usage_mb': round(memory_mb, 2),
            'system_memory_percent': system_memory,
            'cache_size': len(research_questions._cache)
        })
    except Exception:
        return jsonify({
            'status': 'healthy',
            'records_loaded': len(data_loader.df) if data_loader.df is not None else 0
        })


# -------------------------------
# FILTERING AND SEARCH ENDPOINTS
# -------------------------------
@app.route('/api/query', methods=['POST'])
def query_data():
    try:
        data = request.get_json() or {}
        filters = data.get('filters', {})
        chunk_size = data.get('chunk_size', 100000)
        offset = data.get('offset', 0)

        chunk_df, total = query_engine.apply_filters_chunked(filters, chunk_size, offset)

        return jsonify({
            'success': True,
            'total_count': total,
            'chunk_size': len(chunk_df),
            'offset': offset,
            'has_more': (offset + len(chunk_df)) < total,
            'data': chunk_df.to_dict('records')
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/search', methods=['POST'])
def search_data():
    try:
        data = request.get_json() or {}
        query_text = data.get('query', '')
        chunk_size = data.get('chunk_size', 100000)
        offset = data.get('offset', 0)

        filters = search_parser.parse(query_text)
        chunk_df, total = query_engine.apply_filters_chunked(filters, chunk_size, offset)

        return jsonify({
            'success': True,
            'parsed_filters': filters,
            'total_count': total,
            'chunk_size': len(chunk_df),
            'offset': offset,
            'has_more': (offset + len(chunk_df)) < total,
            'data': chunk_df.to_dict('records')
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


# -------------------------------
# RESEARCH ENDPOINTS
# -------------------------------
def standard_research_handler(func, endpoint_name):
    try:
        data = request.get_json() if request.method == 'POST' else {}
        filters = (data or {}).get('filters', {})
        return jsonify(func(filters))
    except Exception as e:
        print(f"Error in {endpoint_name}: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


# All your research endpoints preserved exactly:

@app.route('/api/research/day-of-week', methods=['GET', 'POST'])
@with_request_limit
def day_of_week_analysis():
    return standard_research_handler(research_questions.day_of_week_analysis, "day_of_week")

@app.route('/api/research/stream/day-of-week', methods=['POST'])
def stream_day_of_week():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.day_of_week_analysis, filters)

@app.route('/api/research/severity-over-years', methods=['GET', 'POST'])
@with_request_limit
def severity_over_years():
    return standard_research_handler(research_questions.severity_over_years, "severity_over_years")

@app.route('/api/research/stream/severity-over-years', methods=['POST'])
def stream_severity_over_years():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.severity_over_years, filters)

@app.route('/api/research/traffic-control-devices', methods=['GET', 'POST'])
@with_request_limit
def traffic_control_devices():
    return standard_research_handler(research_questions.traffic_control_devices_analysis, "traffic_control_devices")

@app.route('/api/research/stream/traffic-control-devices', methods=['POST'])
def stream_traffic_control_devices():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.traffic_control_devices_analysis, filters)

@app.route('/api/research/contributing-factors', methods=['GET', 'POST'])
@with_request_limit
def contributing_factors():
    return standard_research_handler(research_questions.contributing_factors_analysis, "contributing_factors")

@app.route('/api/research/stream/contributing-factors', methods=['POST'])
def stream_contributing_factors():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.contributing_factors_analysis, filters)

@app.route('/api/research/time-of-day', methods=['GET', 'POST'])
@with_request_limit
def time_of_day():
    return standard_research_handler(research_questions.time_of_day_analysis, "time_of_day")

@app.route('/api/research/stream/time-of-day', methods=['POST'])
def stream_time_of_day():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.time_of_day_analysis, filters)

@app.route('/api/research/borough-locations', methods=['GET', 'POST'])
@with_request_limit
def borough_locations():
    return standard_research_handler(research_questions.borough_locations_analysis, "borough_locations")

@app.route('/api/research/stream/borough-locations', methods=['POST'])
def stream_borough_locations():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.borough_locations_analysis, filters)

@app.route('/api/research/driver-gender', methods=['GET', 'POST'])
@with_request_limit
def driver_gender():
    return standard_research_handler(research_questions.driver_gender_analysis, "driver_gender")

@app.route('/api/research/stream/driver-gender', methods=['POST'])
def stream_driver_gender():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.driver_gender_analysis, filters)

@app.route('/api/research/vehicle-makes', methods=['GET', 'POST'])
@with_request_limit
def vehicle_makes():
    return standard_research_handler(research_questions.vehicle_makes_analysis, "vehicle_makes")

@app.route('/api/research/stream/vehicle-makes', methods=['POST'])
def stream_vehicle_makes():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.vehicle_makes_analysis, filters)

@app.route('/api/research/injury-severity-by-age', methods=['GET', 'POST'])
@with_request_limit
def injury_severity_by_age():
    return standard_research_handler(research_questions.injury_severity_by_age_analysis, "injury_severity_by_age")

@app.route('/api/research/stream/injury-severity-by-age', methods=['POST'])
def stream_injury_severity_by_age():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.injury_severity_by_age_analysis, filters)

@app.route('/api/research/vehicle-positions-roles', methods=['GET', 'POST'])
@with_request_limit
def vehicle_positions_roles():
    return standard_research_handler(research_questions.vehicle_positions_roles_analysis, "vehicle_positions_roles")

@app.route('/api/research/stream/vehicle-positions-roles', methods=['POST'])
def stream_vehicle_positions_roles():
    filters = request.get_json().get('filters', {})
    return StreamingAPI.stream_aggregated_data(research_questions.vehicle_positions_roles_analysis, filters)


# -------------------------------
# DASHBOARD ENDPOINT
# -------------------------------
@app.route('/api/dashboard/charts', methods=['POST'])
def dashboard_charts():
    try:
        data = request.get_json() or {}
        chart_type = data.get('chart_type')
        filters = data.get('filters', {})
        return jsonify(dashboard_api.get_chart_data(chart_type, filters))
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


# -------------------------------
# FILTER OPTIONS
# -------------------------------
@app.route('/api/filters/options', methods=['GET'])
def get_filter_options():
    try:
        return jsonify(query_engine.get_filter_options())
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# -------------------------------
# SERVE REACT APP
# -------------------------------
@app.route('/<path:path>')
def serve_static_files(path):
    return send_from_directory('frontend_build', path)

@app.route('/')
def serve_react_app():
    return send_from_directory('frontend_build', 'index.html')

# -------------------------------
# RUN BACKEND
# -------------------------------
if __name__ == '__main__':
    import sys
    import traceback

    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        print("=" * 50)
        print("UNHANDLED EXCEPTION (app will continue running)")
        print("=" * 50)
        traceback.print_exception(exc_type, exc_value, exc_traceback)
        print("=" * 50)

    sys.excepthook = handle_exception

    try:
        load_data()
    except Exception as e:
        print(f"CRITICAL: Failed to load dataset: {e}")

    try:
        app.run(
            debug=False,
            host='0.0.0.0',   # required for HuggingFace
            port=7860,        # HF default port
            use_reloader=False,
            threaded=True
        )
    except Exception as e:
        print(f"CRITICAL: Server failed to start: {e}")
        traceback.print_exc()
        sys.exit(1)
