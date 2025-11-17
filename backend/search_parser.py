"""
Search Parser Module
Parses free-text search queries and converts them to filter dictionaries
"""

import re
from typing import Dict, List, Any

class SearchParser:
    """Parses natural language search queries into filter dictionaries"""
    
    def __init__(self):
        # Define patterns for common search terms
        self.borough_patterns = {
            'brooklyn': 'Brooklyn',
            'manhattan': 'Manhattan',
            'queens': 'Queens',
            'bronx': 'Bronx',
            'staten island': 'Staten Island',
            'staten': 'Staten Island'
        }
        
        self.time_patterns = {
            'morning': 'morning',
            'afternoon': 'afternoon',
            'evening': 'evening',
            'night': 'night',
            'nighttime': 'night'
        }
        
        self.injury_patterns = {
            'pedestrian': 'Pedestrian',
            'cyclist': 'Cyclist',
            'motorcyclist': 'Motorcyclist',
            'fatal': 'Fatal',
            'injury': 'Injury',
            'injuries': 'Injury'
        }
    
    def parse(self, query: str) -> Dict[str, Any]:
        """
        Parse a free-text search query into filter dictionary
        Example: "Brooklyn 2022 pedestrian crashes" 
        -> {"borough": ["Brooklyn"], "year": [2022], "injury_type": ["Pedestrian"]}
        
        Args:
            query: Free-text search query
        Returns:
            Dictionary of filters
        """
        if not query:
            return {}
        
        query_lower = query.lower()
        filters = {}
        
        # Extract year (4-digit numbers)
        years = re.findall(r'\b(19|20)\d{2}\b', query)
        if years:
            filters['year'] = [int(year[0] + year[1:]) for year in years]
        
        # Extract borough
        for pattern, borough in self.borough_patterns.items():
            if pattern in query_lower:
                filters['borough'] = filters.get('borough', []) + [borough]
        
        # Extract time of day
        for pattern, time in self.time_patterns.items():
            if pattern in query_lower:
                filters['time_of_day'] = filters.get('time_of_day', []) + [time]
        
        # Extract injury type
        for pattern, injury_type in self.injury_patterns.items():
            if pattern in query_lower:
                filters['injury_type'] = filters.get('injury_type', []) + [injury_type]
        
        # Extract vehicle type keywords
        vehicle_keywords = {
            'car': 'Sedan',
            'truck': 'Truck',
            'bus': 'Bus',
            'motorcycle': 'Motorcycle',
            'bike': 'Bicycle',
            'bicycle': 'Bicycle'
        }
        for keyword, vehicle_type in vehicle_keywords.items():
            if keyword in query_lower:
                filters['vehicle_type'] = filters.get('vehicle_type', []) + [vehicle_type]
        
        # Extract weather keywords
        weather_keywords = {
            'rain': 'Rain',
            'rainy': 'Rain',
            'snow': 'Snow',
            'snowy': 'Snow',
            'fog': 'Fog',
            'foggy': 'Fog',
            'clear': 'Clear',
            'sunny': 'Clear'
        }
        for keyword, weather in weather_keywords.items():
            if keyword in query_lower:
                filters['weather'] = filters.get('weather', []) + [weather]
        
        # Extract gender
        if 'male' in query_lower or 'men' in query_lower:
            filters['driver_gender'] = ['M', 'Male']
        elif 'female' in query_lower or 'women' in query_lower:
            filters['driver_gender'] = ['F', 'Female']
        
        # Remove duplicates from lists
        for key, value in filters.items():
            if isinstance(value, list):
                filters[key] = list(set(value))
        
        return filters

