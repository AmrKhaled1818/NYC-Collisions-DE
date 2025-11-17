"""
Research Questions Module
Handles computation for all research questions
"""

import pandas as pd
from typing import Dict, List, Any, Optional
from data_loader import DataLoader
from query_engine import QueryEngine

class ResearchQuestions:
    """Handles all research question computations"""
    
    def __init__(self, data_loader: DataLoader, query_engine: QueryEngine):
        self.data_loader = data_loader
        self.query_engine = query_engine
    
    def _get_filtered_data(self, filters: Dict[str, Any]) -> pd.DataFrame:
        """Get filtered data based on filters"""
        return self.query_engine.apply_filters(filters)
    
    def day_of_week_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Hamza: How does the frequency and severity of motor vehicle collisions 
        vary across different days of the week in NYC?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Try to find day of week column
        day_column = None
        for col in ['DAY OF WEEK', 'Day of Week', 'day_of_week', 'DAY_OF_WEEK', 'WEEKDAY', 'Weekday']:
            if col in df.columns:
                day_column = col
                break
        
        # If no day column, try to extract from date
        if day_column is None:
            date_columns = ['CRASH DATE', 'Crash Date', 'DATE', 'Date']
            for col in date_columns:
                if col in df.columns:
                    try:
                        df['DAY_OF_WEEK'] = pd.to_datetime(df[col]).dt.day_name()
                        day_column = 'DAY_OF_WEEK'
                        break
                    except:
                        pass
        
        if day_column is None:
            return {'success': False, 'message': 'Day of week data not available'}
        
        # Group by day of week
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_stats = df.groupby(day_column).agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum',
            'NUMBER OF PEDESTRIANS INJURED': 'sum',
            'NUMBER OF PEDESTRIANS KILLED': 'sum'
        }).reset_index()
        
        # Calculate totals
        day_stats['total_collisions'] = df.groupby(day_column).size().values
        day_stats['total_injured'] = day_stats.get('NUMBER OF PERSONS INJURED', 0)
        day_stats['total_killed'] = day_stats.get('NUMBER OF PERSONS KILLED', 0)
        
        # Sort by day order
        day_stats['day_order'] = day_stats[day_column].map({day: i for i, day in enumerate(day_order)})
        day_stats = day_stats.sort_values('day_order')
        
        return {
            'success': True,
            'data': day_stats[[day_column, 'total_collisions', 'total_injured', 'total_killed']].to_dict('records')
        }
    
    def severity_over_years(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Hamza: How has the severity of motor vehicle collisions changed over the years in NYC?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Get year column
        year_column = None
        for col in ['YEAR', 'Year', 'year', 'CRASH YEAR', 'Crash Year']:
            if col in df.columns:
                year_column = col
                break
        
        if year_column is None:
            return {'success': False, 'message': 'Year data not available'}
        
        # Group by year
        year_stats = df.groupby(year_column).agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum',
            'NUMBER OF PEDESTRIANS INJURED': 'sum',
            'NUMBER OF PEDESTRIANS KILLED': 'sum'
        }).reset_index()
        
        year_stats['total_collisions'] = df.groupby(year_column).size().values
        year_stats = year_stats.sort_values(year_column)
        
        return {
            'success': True,
            'data': year_stats.to_dict('records')
        }
    
    def traffic_control_devices_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Amr: How do traffic control devices impact collision outcomes?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find traffic control column
        tc_column = None
        for col in ['TRAFFIC CONTROL', 'Traffic Control', 'traffic_control', 'TRAFFIC_CONTROL']:
            if col in df.columns:
                tc_column = col
                break
        
        if tc_column is None:
            return {'success': False, 'message': 'Traffic control data not available'}
        
        # Group by traffic control device
        tc_stats = df.groupby(tc_column).agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum'
        }).reset_index()
        
        tc_stats['total_collisions'] = df.groupby(tc_column).size().values
        tc_stats['injury_rate'] = (tc_stats['NUMBER OF PERSONS INJURED'] / tc_stats['total_collisions'] * 100).round(2)
        tc_stats['fatality_rate'] = (tc_stats['NUMBER OF PERSONS KILLED'] / tc_stats['total_collisions'] * 100).round(2)
        
        tc_stats = tc_stats.sort_values('injury_rate', ascending=False)
        
        return {
            'success': True,
            'data': tc_stats.to_dict('records')
        }
    
    def weather_conditions_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Amr: How do weather conditions influence collision frequency and injury severity?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find weather column
        weather_column = None
        for col in ['WEATHER', 'Weather', 'weather', 'WEATHER CONDITION', 'Weather Condition']:
            if col in df.columns:
                weather_column = col
                break
        
        if weather_column is None:
            return {'success': False, 'message': 'Weather data not available'}
        
        # Group by weather
        weather_stats = df.groupby(weather_column).agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum'
        }).reset_index()
        
        weather_stats['total_collisions'] = df.groupby(weather_column).size().values
        weather_stats['injury_rate'] = (weather_stats['NUMBER OF PERSONS INJURED'] / weather_stats['total_collisions'] * 100).round(2)
        weather_stats['fatality_rate'] = (weather_stats['NUMBER OF PERSONS KILLED'] / weather_stats['total_collisions'] * 100).round(2)
        
        weather_stats = weather_stats.sort_values('total_collisions', ascending=False)
        
        return {
            'success': True,
            'data': weather_stats.to_dict('records')
        }
    
    def time_of_day_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Eyad Hussein: Does time of day significantly affect frequency or severity of collisions?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find time column
        time_column = None
        for col in ['CRASH TIME', 'Crash Time', 'TIME', 'Time', 'TIME OF DAY', 'Time of Day']:
            if col in df.columns:
                time_column = col
                break
        
        # Categorize time into periods
        if time_column:
            try:
                df['TIME_PERIOD'] = pd.to_datetime(df[time_column], format='%H:%M', errors='coerce').dt.hour
                df['TIME_PERIOD'] = df['TIME_PERIOD'].apply(self._categorize_time)
            except:
                df['TIME_PERIOD'] = 'Unknown'
        else:
            df['TIME_PERIOD'] = 'Unknown'
        
        # Group by time period
        time_stats = df.groupby('TIME_PERIOD').agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum'
        }).reset_index()
        
        time_stats['total_collisions'] = df.groupby('TIME_PERIOD').size().values
        
        period_order = ['Morning', 'Afternoon', 'Evening', 'Night']
        time_stats['period_order'] = time_stats['TIME_PERIOD'].map({p: i for i, p in enumerate(period_order)})
        time_stats = time_stats.sort_values('period_order')
        
        return {
            'success': True,
            'data': time_stats[['TIME_PERIOD', 'total_collisions', 'NUMBER OF PERSONS INJURED', 'NUMBER OF PERSONS KILLED']].to_dict('records')
        }
    
    def _categorize_time(self, hour: float) -> str:
        """Categorize hour into time period"""
        if pd.isna(hour):
            return 'Unknown'
        hour = int(hour)
        if 5 <= hour < 12:
            return 'Morning'
        elif 12 <= hour < 17:
            return 'Afternoon'
        elif 17 <= hour < 22:
            return 'Evening'
        else:
            return 'Night'
    
    def borough_locations_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Eyad Hussein: Are collisions more likely in certain boroughs or locations?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find borough column
        borough_column = None
        for col in ['BOROUGH', 'Borough', 'borough']:
            if col in df.columns:
                borough_column = col
                break
        
        if borough_column is None:
            return {'success': False, 'message': 'Borough data not available'}
        
        # Group by borough
        borough_stats = df.groupby(borough_column).agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum'
        }).reset_index()
        
        borough_stats['total_collisions'] = df.groupby(borough_column).size().values
        borough_stats['collision_rate'] = (borough_stats['total_collisions'] / len(df) * 100).round(2)
        
        borough_stats = borough_stats.sort_values('total_collisions', ascending=False)
        
        return {
            'success': True,
            'data': borough_stats.to_dict('records')
        }
    
    def driver_gender_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Aly Hussam: Is there a significant difference between male and female drivers?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find gender column
        gender_column = None
        for col in ['DRIVER GENDER', 'Driver Gender', 'driver_gender', 'GENDER', 'Gender']:
            if col in df.columns:
                gender_column = col
                break
        
        if gender_column is None:
            return {'success': False, 'message': 'Driver gender data not available'}
        
        # Group by gender
        gender_stats = df.groupby(gender_column).agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum'
        }).reset_index()
        
        gender_stats['total_collisions'] = df.groupby(gender_column).size().values
        gender_stats['percentage'] = (gender_stats['total_collisions'] / len(df) * 100).round(2)
        
        return {
            'success': True,
            'data': gender_stats.to_dict('records')
        }
    
    def vehicle_makes_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Aly Hussam: Which vehicle makes are most frequently involved in collisions?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find vehicle make column
        make_column = None
        for col in ['VEHICLE MAKE', 'Vehicle Make', 'vehicle_make', 'MAKE', 'Make']:
            if col in df.columns:
                make_column = col
                break
        
        if make_column is None:
            return {'success': False, 'message': 'Vehicle make data not available'}
        
        # Group by make, get top 20
        make_stats = df.groupby(make_column).size().reset_index(name='count')
        make_stats = make_stats.sort_values('count', ascending=False).head(20)
        
        return {
            'success': True,
            'data': make_stats.to_dict('records')
        }
    
    def injury_severity_by_age_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Eyad Ibrahim: How does injury severity vary by age group across different boroughs?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find age and borough columns
        age_column = None
        for col in ['AGE', 'Age', 'age', 'PERSON AGE', 'Person Age']:
            if col in df.columns:
                age_column = col
                break
        
        borough_column = None
        for col in ['BOROUGH', 'Borough', 'borough']:
            if col in df.columns:
                borough_column = col
                break
        
        if age_column is None or borough_column is None:
            return {'success': False, 'message': 'Age or borough data not available'}
        
        # Categorize age
        df['AGE_GROUP'] = df[age_column].apply(self._categorize_age)
        
        # Group by age group and borough
        age_borough_stats = df.groupby([borough_column, 'AGE_GROUP']).agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum'
        }).reset_index()
        
        age_borough_stats['total_collisions'] = df.groupby([borough_column, 'AGE_GROUP']).size().values
        
        return {
            'success': True,
            'data': age_borough_stats.to_dict('records')
        }
    
    def _categorize_age(self, age: float) -> str:
        """Categorize age into age groups"""
        if pd.isna(age):
            return 'Unknown'
        age = int(age)
        if age < 18:
            return 'Under 18'
        elif 18 <= age < 30:
            return '18-29'
        elif 30 <= age < 45:
            return '30-44'
        elif 45 <= age < 60:
            return '45-59'
        elif 60 <= age < 75:
            return '60-74'
        else:
            return '75+'
    
    def vehicle_positions_roles_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Eyad Ibrahim: What vehicle positions and person roles are most associated with severe injuries?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find position and role columns
        position_column = None
        for col in ['VEHICLE POSITION', 'Vehicle Position', 'vehicle_position', 'POSITION', 'Position']:
            if col in df.columns:
                position_column = col
                break
        
        role_column = None
        for col in ['PERSON ROLE', 'Person Role', 'person_role', 'ROLE', 'Role']:
            if col in df.columns:
                role_column = col
                break
        
        results = {}
        
        if position_column:
            position_stats = df.groupby(position_column).agg({
                'NUMBER OF PERSONS INJURED': 'sum',
                'NUMBER OF PERSONS KILLED': 'sum'
            }).reset_index()
            position_stats['total_collisions'] = df.groupby(position_column).size().values
            position_stats['severity_rate'] = (position_stats['NUMBER OF PERSONS KILLED'] / position_stats['total_collisions'] * 100).round(2)
            position_stats = position_stats.sort_values('severity_rate', ascending=False)
            results['vehicle_positions'] = position_stats.to_dict('records')
        
        if role_column:
            role_stats = df.groupby(role_column).agg({
                'NUMBER OF PERSONS INJURED': 'sum',
                'NUMBER OF PERSONS KILLED': 'sum'
            }).reset_index()
            role_stats['total_collisions'] = df.groupby(role_column).size().values
            role_stats['severity_rate'] = (role_stats['NUMBER OF PERSONS KILLED'] / role_stats['total_collisions'] * 100).round(2)
            role_stats = role_stats.sort_values('severity_rate', ascending=False)
            results['person_roles'] = role_stats.to_dict('records')
        
        if not results:
            return {'success': False, 'message': 'Position or role data not available'}
        
        return {
            'success': True,
            **results
        }

