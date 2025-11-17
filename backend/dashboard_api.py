"""
Dashboard API Module
Provides data for different chart types in the dashboard
"""

import pandas as pd
from typing import Dict, List, Any, Optional
from data_loader import DataLoader
from query_engine import QueryEngine

class DashboardAPI:
    """Handles dashboard chart data generation"""
    
    def __init__(self, data_loader: DataLoader, query_engine: QueryEngine):
        self.data_loader = data_loader
        self.query_engine = query_engine
    
    def get_chart_data(self, chart_type: str, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Get data for a specific chart type
        Args:
            chart_type: Type of chart (bar, line, pie, heatmap, map)
            filters: Optional filters to apply
        Returns:
            Dictionary with chart data
        """
        filters = filters or {}
        df = self.query_engine.apply_filters(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        chart_type = chart_type.lower()
        
        if chart_type == 'bar':
            return self._get_bar_chart_data(df, filters)
        elif chart_type == 'line':
            return self._get_line_chart_data(df, filters)
        elif chart_type == 'pie':
            return self._get_pie_chart_data(df, filters)
        elif chart_type == 'heatmap':
            return self._get_heatmap_data(df, filters)
        elif chart_type == 'map':
            return self._get_map_data(df, filters)
        else:
            return {'success': False, 'message': f'Unknown chart type: {chart_type}'}
    
    def _get_bar_chart_data(self, df: pd.DataFrame, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data for bar charts"""
        # Default: collisions by borough
        borough_column = None
        for col in ['BOROUGH', 'Borough', 'borough']:
            if col in df.columns:
                borough_column = col
                break
        
        if borough_column:
            borough_stats = df.groupby(borough_column).agg({
                'NUMBER OF PERSONS INJURED': 'sum',
                'NUMBER OF PERSONS KILLED': 'sum'
            }).reset_index()
            borough_stats['total_collisions'] = df.groupby(borough_column).size().values
            
            return {
                'success': True,
                'chart_type': 'bar',
                'data': borough_stats.to_dict('records'),
                'x_axis': borough_column,
                'y_axis': ['total_collisions', 'NUMBER OF PERSONS INJURED', 'NUMBER OF PERSONS KILLED']
            }
        
        return {'success': False, 'message': 'Bar chart data not available'}
    
    def _get_line_chart_data(self, df: pd.DataFrame, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data for line charts"""
        # Default: trends over time
        year_column = None
        for col in ['YEAR', 'Year', 'year', 'CRASH YEAR', 'Crash Year']:
            if col in df.columns:
                year_column = col
                break
        
        if year_column:
            year_stats = df.groupby(year_column).agg({
                'NUMBER OF PERSONS INJURED': 'sum',
                'NUMBER OF PERSONS KILLED': 'sum'
            }).reset_index()
            year_stats['total_collisions'] = df.groupby(year_column).size().values
            year_stats = year_stats.sort_values(year_column)
            
            return {
                'success': True,
                'chart_type': 'line',
                'data': year_stats.to_dict('records'),
                'x_axis': year_column,
                'y_axis': ['total_collisions', 'NUMBER OF PERSONS INJURED', 'NUMBER OF PERSONS KILLED']
            }
        
        return {'success': False, 'message': 'Line chart data not available'}
    
    def _get_pie_chart_data(self, df: pd.DataFrame, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data for pie charts"""
        # Default: distribution by borough
        borough_column = None
        for col in ['BOROUGH', 'Borough', 'borough']:
            if col in df.columns:
                borough_column = col
                break
        
        if borough_column:
            borough_counts = df[borough_column].value_counts().reset_index()
            borough_counts.columns = ['label', 'value']
            
            return {
                'success': True,
                'chart_type': 'pie',
                'data': borough_counts.to_dict('records')
            }
        
        return {'success': False, 'message': 'Pie chart data not available'}
    
    def _get_heatmap_data(self, df: pd.DataFrame, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data for heatmaps"""
        # Default: collisions by borough and time period
        borough_column = None
        for col in ['BOROUGH', 'Borough', 'borough']:
            if col in df.columns:
                borough_column = col
                break
        
        time_column = None
        for col in ['CRASH TIME', 'Crash Time', 'TIME', 'Time']:
            if col in df.columns:
                time_column = col
                break
        
        if borough_column and time_column:
            try:
                df['TIME_PERIOD'] = pd.to_datetime(df[time_column], format='%H:%M', errors='coerce').dt.hour
                df['TIME_PERIOD'] = df['TIME_PERIOD'].apply(lambda x: f"{int(x)}:00" if pd.notna(x) else 'Unknown')
            except:
                df['TIME_PERIOD'] = 'Unknown'
            
            heatmap_data = df.groupby([borough_column, 'TIME_PERIOD']).size().reset_index(name='count')
            
            return {
                'success': True,
                'chart_type': 'heatmap',
                'data': heatmap_data.to_dict('records'),
                'x_axis': 'TIME_PERIOD',
                'y_axis': borough_column,
                'value': 'count'
            }
        
        return {'success': False, 'message': 'Heatmap data not available'}
    
    def _get_map_data(self, df: pd.DataFrame, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data for map visualizations"""
        # Try to find latitude and longitude columns
        lat_column = None
        lon_column = None
        
        for col in ['LATITUDE', 'Latitude', 'latitude', 'LAT', 'Lat']:
            if col in df.columns:
                lat_column = col
                break
        
        for col in ['LONGITUDE', 'Longitude', 'longitude', 'LON', 'Lon', 'LNG', 'Lng']:
            if col in df.columns:
                lon_column = col
                break
        
        if lat_column and lon_column:
            # Sample data for map (limit to avoid too many points)
            map_data = df[[lat_column, lon_column]].dropna().head(1000)
            
            return {
                'success': True,
                'chart_type': 'map',
                'data': map_data.to_dict('records'),
                'latitude': lat_column,
                'longitude': lon_column
            }
        
        # Fallback: use borough data
        borough_column = None
        for col in ['BOROUGH', 'Borough', 'borough']:
            if col in df.columns:
                borough_column = col
                break
        
        if borough_column:
            borough_counts = df[borough_column].value_counts().reset_index()
            borough_counts.columns = ['borough', 'count']
            
            return {
                'success': True,
                'chart_type': 'map',
                'data': borough_counts.to_dict('records'),
                'group_by': 'borough'
            }
        
        return {'success': False, 'message': 'Map data not available'}

