"""
Streaming API Module
Handles Server-Sent Events (SSE) for streaming data to frontend
"""

from flask import Response, jsonify
from typing import Dict, Any, Callable, Iterator
import json
import time

class StreamingAPI:
    """Handles streaming responses for research endpoints"""
    
    @staticmethod
    def stream_research_data(research_method: Callable, filters: Dict[str, Any] = None, 
                            chunk_size: int = 1000) -> Response:
        """
        Stream research data using Server-Sent Events
        Args:
            research_method: The research question method to call
            filters: Filter criteria
            chunk_size: Number of records per chunk
        Returns:
            Flask Response with SSE stream
        """
        def generate():
            try:
                # Send initial message
                yield f"data: {json.dumps({'type': 'start', 'message': 'Starting data stream...'})}\n\n"
                
                # Get the data
                result = research_method(filters or {})
                
                if not result.get('success', False):
                    yield f"data: {json.dumps({'type': 'error', 'message': result.get('message', 'Unknown error')})}\n\n"
                    return
                
                data = result.get('data', [])
                total = len(data)
                
                # Send progress update
                yield f"data: {json.dumps({'type': 'progress', 'total': total, 'loaded': 0})}\n\n"
                
                # Stream data in chunks
                for i in range(0, total, chunk_size):
                    chunk = data[i:i + chunk_size]
                    yield f"data: {json.dumps({'type': 'data', 'chunk': chunk, 'offset': i, 'total': total})}\n\n"
                    time.sleep(0.01)  # Small delay to prevent overwhelming the client
                
                # Send completion message
                yield f"data: {json.dumps({'type': 'complete', 'total': total})}\n\n"
                
            except Exception as e:
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
        
        return Response(
            generate(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',
                'Connection': 'keep-alive'
            }
        )
    
    @staticmethod
    def stream_aggregated_data(query_func: Callable, filters: Dict[str, Any] = None) -> Response:
        """
        Stream aggregated data directly (for SQL aggregation results)
        This is faster as it sends the complete result immediately
        """
        def generate():
            try:
                yield f"data: {json.dumps({'type': 'start', 'message': 'Querying database...'})}\n\n"
                
                # Execute query
                result = query_func(filters or {})
                
                if not result.get('success', False):
                    yield f"data: {json.dumps({'type': 'error', 'message': result.get('message', 'Unknown error')})}\n\n"
                    return
                
                # Extract data - check for common keys
                data = result.get('data', [])
                data_key = 'data'
                
                if not data:
                    # Try other common keys
                    for key in ['vehicle_positions', 'person_roles', 'day_of_week', 'years', 'time_periods', 
                               'boroughs', 'genders', 'vehicle_makes', 'age_groups', 'factors', 'devices']:
                        if key in result:
                            data = result[key]
                            data_key = key
                            break
                
                # For endpoints that return structured data (like vehicle_positions), 
                # send the entire result structure, not just the array
                if data_key != 'data' and data_key in result:
                    # Send the structured result (e.g., { vehicle_positions: [...] })
                    payload = {data_key: data}
                else:
                    # Send array directly for endpoints that use 'data' key
                    payload = data
                
                # Send progress
                yield f"data: {json.dumps({'type': 'progress', 'total': len(data) if isinstance(data, list) else 1, 'loaded': 0})}\n\n"
                
                # Send complete data (aggregated results are small)
                yield f"data: {json.dumps({'type': 'data', 'chunk': payload, 'offset': 0, 'total': len(data) if isinstance(data, list) else 1})}\n\n"
                
                # Complete
                yield f"data: {json.dumps({'type': 'complete', 'total': len(data) if isinstance(data, list) else 1})}\n\n"
                
            except Exception as e:
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
        
        return Response(
            generate(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',
                'Connection': 'keep-alive'
            }
        )

