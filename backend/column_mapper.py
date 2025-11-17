"""
Dynamic Column Mapper Module
Intelligently maps filter keys to actual column names using pattern matching
instead of hardcoded mappings
"""

import re
from typing import Optional, Dict, List
from difflib import SequenceMatcher

class ColumnMapper:
    """Dynamically maps filter keys to dataset columns using intelligent matching"""
    
    def __init__(self, available_columns: List[str]):
        """
        Initialize with available columns from the dataset
        Args:
            available_columns: List of column names in the dataset
        """
        self.available_columns = [str(col).strip() for col in available_columns]
        self._normalized_columns = {col: self._normalize_column_name(col) for col in self.available_columns}
        self._column_cache: Dict[str, Optional[str]] = {}
    
    def _normalize_column_name(self, column_name: str) -> str:
        """
        Normalize column name for comparison
        - Convert to lowercase
        - Replace spaces with underscores
        - Remove special characters
        """
        normalized = column_name.lower().strip()
        # Replace spaces and common separators with underscores
        normalized = re.sub(r'[\s\-\.]+', '_', normalized)
        # Remove special characters except underscores
        normalized = re.sub(r'[^a-z0-9_]', '', normalized)
        # Remove multiple underscores
        normalized = re.sub(r'_+', '_', normalized)
        return normalized.strip('_')
    
    def _similarity_score(self, str1: str, str2: str) -> float:
        """Calculate similarity score between two strings"""
        return SequenceMatcher(None, str1, str2).ratio()
    
    def find_column(self, filter_key: str, semantic_hints: Optional[List[str]] = None) -> Optional[str]:
        """
        Find the best matching column for a filter key
        Args:
            filter_key: The filter key to map (e.g., 'borough', 'vehicle_type')
            semantic_hints: Optional list of semantic hints/keywords to help matching
        Returns:
            Best matching column name or None
        """
        # Check cache first
        if filter_key in self._column_cache:
            return self._column_cache[filter_key]
        
        # Normalize the filter key
        normalized_key = self._normalize_column_name(filter_key)
        
        # Direct exact match (case-insensitive)
        for col in self.available_columns:
            if col.lower() == filter_key.lower():
                self._column_cache[filter_key] = col
                return col
        
        # Exact normalized match
        for col, norm_col in self._normalized_columns.items():
            if norm_col == normalized_key:
                self._column_cache[filter_key] = col
                return col
        
        # Partial match (contains)
        for col, norm_col in self._normalized_columns.items():
            if normalized_key in norm_col or norm_col in normalized_key:
                self._column_cache[filter_key] = col
                return col
        
        # Semantic matching with hints
        if semantic_hints:
            best_match = None
            best_score = 0.0
            
            for col, norm_col in self._normalized_columns.items():
                # Check if any hint matches
                for hint in semantic_hints:
                    normalized_hint = self._normalize_column_name(hint)
                    if normalized_hint in norm_col or norm_col in normalized_hint:
                        score = self._similarity_score(normalized_key, norm_col)
                        if score > best_score:
                            best_score = score
                            best_match = col
            
            if best_match and best_score > 0.3:  # Threshold for semantic matching
                self._column_cache[filter_key] = best_match
                return best_match
        
        # Fuzzy matching as last resort
        best_match = None
        best_score = 0.0
        
        for col, norm_col in self._normalized_columns.items():
            score = self._similarity_score(normalized_key, norm_col)
            if score > best_score:
                best_score = score
                best_match = col
        
        # Only return if similarity is above threshold
        if best_match and best_score > 0.6:
            self._column_cache[filter_key] = best_match
            return best_match
        
        self._column_cache[filter_key] = None
        return None
    
    def get_semantic_hints(self, filter_key: str) -> List[str]:
        """
        Get semantic hints for common filter keys
        This helps with matching when column names vary significantly
        """
        hints_map = {
            'borough': ['borough', 'location', 'area', 'district'],
            'year': ['year', 'date', 'crash year', 'collision year'],
            'vehicle_type': ['vehicle type', 'vehicle', 'type', 'veh type'],
            'contributing_factor': ['contributing', 'factor', 'cause', 'reason'],
            'injury_type': ['injury', 'type', 'person type'],
            'time_of_day': ['time', 'hour', 'period', 'time of day'],
            'driver_gender': ['gender', 'sex', 'driver gender', 'person gender'],
            'vehicle_make': ['make', 'manufacturer', 'brand', 'vehicle make'],
            'age_group': ['age', 'person age', 'age group'],
            'weather': ['weather', 'condition', 'weather condition'],
            'traffic_control': ['traffic', 'control', 'device', 'signal', 'sign']
        }
        
        normalized_key = self._normalize_column_name(filter_key)
        for key, hints in hints_map.items():
            if self._normalize_column_name(key) == normalized_key:
                return hints
        
        return [filter_key]
    
    def map_filter_to_column(self, filter_key: str) -> Optional[str]:
        """
        Main method to map a filter key to a column
        Uses semantic hints automatically
        """
        hints = self.get_semantic_hints(filter_key)
        return self.find_column(filter_key, hints)
    
    def get_all_mappings(self) -> Dict[str, Optional[str]]:
        """
        Get all possible filter mappings
        Useful for debugging and frontend integration
        """
        common_filters = [
            'borough', 'year', 'vehicle_type', 'contributing_factor',
            'injury_type', 'time_of_day', 'driver_gender', 'vehicle_make',
            'age_group', 'weather', 'traffic_control'
        ]
        
        mappings = {}
        for filter_key in common_filters:
            mappings[filter_key] = self.map_filter_to_column(filter_key)
        
        return mappings

