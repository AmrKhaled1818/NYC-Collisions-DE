"""
Query Engine Module
Handles filtering and querying of the dataset
"""

import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from data_loader import DataLoader
from column_mapper import ColumnMapper

class QueryEngine:
    """Handles filtering and querying operations"""
    
    def __init__(self, data_loader: DataLoader):
        self.data_loader = data_loader
        self.column_mapper: Optional[ColumnMapper] = None
        self._initialize_column_mapper()
    
    def _initialize_column_mapper(self):
        """Initialize column mapper with available columns"""
        df = self.data_loader.get_data()
        if df is not None and not df.empty:
            self.column_mapper = ColumnMapper(list(df.columns))
    
    def apply_filters(self, filters: Dict[str, Any]) -> pd.DataFrame:
        """
        Apply multiple filters to the dataset
        Args:
            filters: Dictionary of filter criteria
                Example: {
                    "borough": ["Brooklyn", "Manhattan"],
                    "year": [2022, 2023],
                    "vehicle_type": ["Sedan"]
                }
        Returns:
            Filtered DataFrame
        """
        df = self.data_loader.get_data()
        if df is None or df.empty:
            return pd.DataFrame()
        
        filtered_df = df.copy()
        
        # Apply each filter
        for filter_key, filter_value in filters.items():
            if filter_value is None or (isinstance(filter_value, list) and len(filter_value) == 0):
                continue
            
            # Map filter keys to possible column names
            column_name = self._map_filter_to_column(filter_key)
            if column_name is None or column_name not in filtered_df.columns:
                continue
            
            # Apply filter based on type
            if isinstance(filter_value, list):
                # Multiple values (OR condition)
                filtered_df = filtered_df[filtered_df[column_name].isin(filter_value)]
            elif isinstance(filter_value, dict):
                # Range or comparison filters
                if 'min' in filter_value:
                    filtered_df = filtered_df[filtered_df[column_name] >= filter_value['min']]
                if 'max' in filter_value:
                    filtered_df = filtered_df[filtered_df[column_name] <= filter_value['max']]
            else:
                # Single value
                filtered_df = filtered_df[filtered_df[column_name] == filter_value]
        
        return filtered_df
    
    def apply_filters_chunked(self, filters: Dict[str, Any], chunk_size: int = 100000, offset: int = 0) -> Tuple[pd.DataFrame, int]:
        """
        Apply filters and return a chunk of results
        Args:
            filters: Dictionary of filter criteria
            chunk_size: Number of rows to return (default 100k)
            offset: Starting row index (for pagination)
        Returns:
            Tuple of (DataFrame chunk, total count)
        """
        # First apply all filters to get filtered dataset
        filtered_df = self.apply_filters(filters)
        total_count = len(filtered_df)
        
        # Return chunk
        end_index = min(offset + chunk_size, total_count)
        chunk_df = filtered_df.iloc[offset:end_index]
        
        return chunk_df, total_count
    
    def _map_filter_to_column(self, filter_key: str) -> Optional[str]:
        """
        Map filter key to actual column name in dataset
        Uses dynamic column mapper instead of hardcoded mappings
        """
        if self.column_mapper is None:
            self._initialize_column_mapper()
        
        if self.column_mapper is None:
            return None
        
        return self.column_mapper.map_filter_to_column(filter_key)
    
    def get_filter_options(self) -> Dict[str, List[Any]]:
        """
        Get available values for each filter field
        Uses dynamic column mapping instead of hardcoded mappings
        Returns dictionary of filter options
        """
        df = self.data_loader.get_data()
        if df is None or df.empty:
            return {}
        
        if self.column_mapper is None:
            self._initialize_column_mapper()
        
        options = {}
        
        # Common filter keys to check
        common_filters = [
            'borough', 'vehicle_type', 'contributing_factor', 'injury_type',
            'driver_gender', 'vehicle_make', 'weather', 'traffic_control'
        ]
        
        for filter_key in common_filters:
            column_name = self._map_filter_to_column(filter_key)
            if column_name and column_name in df.columns:
                unique_values = df[column_name].dropna().unique().tolist()
                # Limit to 100 most common values for performance
                if len(unique_values) > 100:
                    value_counts = df[column_name].value_counts().head(100)
                    unique_values = value_counts.index.tolist()
                options[filter_key] = sorted([str(v) for v in unique_values if str(v) != 'nan' and str(v) != ''])
        
        # Get year range using dynamic mapping
        year_column = self._map_filter_to_column('year')
        if year_column and year_column in df.columns:
            try:
                year_series = pd.to_numeric(df[year_column], errors='coerce').dropna()
                if len(year_series) > 0:
                    options['year'] = {
                        'min': int(year_series.min()),
                        'max': int(year_series.max()),
                        'available': sorted(year_series.unique().astype(int).tolist())
                    }
            except:
                pass
        
        # Also return column mappings for debugging/frontend
        if self.column_mapper:
            options['_column_mappings'] = self.column_mapper.get_all_mappings()
        
        return options

