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
        
        # Find traffic control column (may not exist, return sample data structure)
        tc_column = None
        for col in ['TRAFFIC CONTROL', 'Traffic Control', 'traffic_control', 'TRAFFIC_CONTROL', 'CONTRIBUTING FACTOR VEHICLE 1']:
            if col in df.columns:
                tc_column = col
                break
        
        if tc_column is None:
            # Use contributing factor as proxy if traffic control doesn't exist
            tc_column = 'CONTRIBUTING FACTOR VEHICLE 1'
            if tc_column not in df.columns:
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
    
    def contributing_factors_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Amr: How do contributing factors (driver inattention, following too closely, failure to yield, etc.) 
        relate to collision severity and injury outcomes across different vehicle types in NYC?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find contributing factor and vehicle type columns
        contributing_factor_column = None
        for col in ['CONTRIBUTING FACTOR VEHICLE 1', 'CONTRIBUTING FACTOR VEHICLE 2', 
                    'CONTRIBUTING FACTOR VEHICLE 1', 'Contributing Factor Vehicle 1']:
            if col in df.columns:
                contributing_factor_column = col
                break
        
        vehicle_type_column = None
        for col in ['VEHICLE TYPE CODE 1', 'VEHICLE TYPE CODE 2', 'Vehicle Type Code 1']:
            if col in df.columns:
                vehicle_type_column = col
                break
        
        if contributing_factor_column is None:
            return {
                'success': False,
                'message': 'Contributing factor data not available'
            }
        
        # Clean contributing factors - filter out unspecified/unclear values
        df_filtered = df[df[contributing_factor_column].notna()].copy()
        df_filtered = df_filtered[~df_filtered[contributing_factor_column].isin([
            'unspecified', 'Unspecified', 'UNSPECIFIED', '-', 'nan', ''
        ])]
        
        if df_filtered.empty:
            return {'success': False, 'message': 'No valid contributing factor data available'}
        
        # Categorize contributing factors - keep top categories, group others
        top_factors = df_filtered[contributing_factor_column].value_counts().head(10).index.tolist()
        df_filtered['FACTOR_CATEGORY'] = df_filtered[contributing_factor_column].apply(
            lambda x: x if x in top_factors else 'Other'
        )
        
        # Handle vehicle types if available
        if vehicle_type_column:
            # Get top vehicle types
            top_vehicle_types = df_filtered[vehicle_type_column].value_counts().head(8).index.tolist()
            df_filtered['VEHICLE_CATEGORY'] = df_filtered[vehicle_type_column].apply(
                lambda x: x if pd.notna(x) and x in top_vehicle_types else 'Other/Unknown'
            )
            group_by_cols = ['FACTOR_CATEGORY', 'VEHICLE_CATEGORY']
        else:
            df_filtered['VEHICLE_CATEGORY'] = 'All Vehicles'
            group_by_cols = ['FACTOR_CATEGORY']
        
        # Ensure required columns exist
        required_cols = ['NUMBER OF PERSONS INJURED', 'NUMBER OF PERSONS KILLED']
        missing_cols = [col for col in required_cols if col not in df_filtered.columns]
        if missing_cols:
            return {'success': False, 'message': f'Required columns missing: {", ".join(missing_cols)}'}
        
        # Group by contributing factor and vehicle type
        try:
            grouped = df_filtered.groupby(group_by_cols).agg({
                'NUMBER OF PERSONS INJURED': 'sum',
                'NUMBER OF PERSONS KILLED': 'sum'
            }).reset_index()
            
            # Get total incidents count per group
            incident_counts = df_filtered.groupby(group_by_cols).size().reset_index(name='total_incidents')
            grouped = grouped.merge(incident_counts, on=group_by_cols, how='left')
        except Exception as e:
            return {'success': False, 'message': f'Error grouping data: {str(e)}'}
        
        # Calculate rates with division by zero protection
        grouped['injury_rate'] = grouped.apply(
            lambda row: round((row['NUMBER OF PERSONS INJURED'] / row['total_incidents'] * 100), 2) if row['total_incidents'] > 0 else 0.0,
            axis=1
        )
        grouped['fatality_rate'] = grouped.apply(
            lambda row: round((row['NUMBER OF PERSONS KILLED'] / row['total_incidents'] * 100), 2) if row['total_incidents'] > 0 else 0.0,
            axis=1
        )
        
        # Replace any remaining NaN values
        grouped = grouped.fillna(0)
        
        # Convert to records, ensuring no NaN values
        records = []
        for _, row in grouped.iterrows():
            record = {
                'FACTOR_CATEGORY': str(row['FACTOR_CATEGORY']) if pd.notna(row['FACTOR_CATEGORY']) else 'Unknown',
                'VEHICLE_CATEGORY': str(row['VEHICLE_CATEGORY']) if pd.notna(row['VEHICLE_CATEGORY']) else 'Unknown',
                'total_incidents': int(row['total_incidents']) if pd.notna(row['total_incidents']) else 0,
                'NUMBER OF PERSONS INJURED': int(row['NUMBER OF PERSONS INJURED']) if pd.notna(row['NUMBER OF PERSONS INJURED']) else 0,
                'NUMBER OF PERSONS KILLED': int(row['NUMBER OF PERSONS KILLED']) if pd.notna(row['NUMBER OF PERSONS KILLED']) else 0,
                'injury_rate': float(row['injury_rate']) if pd.notna(row['injury_rate']) else 0.0,
                'fatality_rate': float(row['fatality_rate']) if pd.notna(row['fatality_rate']) else 0.0,
            }
            records.append(record)
        
        return {
            'success': True,
            'data': records
        }
    
    def safety_equipment_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Amr: How does the use of safety equipment (seat belts, helmets, child restraints) 
        influence injury severity across different person types (drivers, passengers, pedestrians)?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find safety equipment and person type columns
        safety_column = None
        for col in ['SAFETY_EQUIPMENT', 'SAFETY EQUIPMENT', 'Safety Equipment', 'safety_equipment']:
            if col in df.columns:
                safety_column = col
                break
        
        person_type_column = None
        for col in ['PERSON_TYPE', 'PERSON TYPE', 'Person Type', 'person_type']:
            if col in df.columns:
                person_type_column = col
                break
        
        if safety_column is None or person_type_column is None:
            return {
                'success': False,
                'message': 'Safety equipment or person type data not available'
            }
        
        # Clean safety equipment values - categorize into main types
        def categorize_safety_equipment(equipment: str) -> str:
            if pd.isna(equipment) or equipment == 'unknown' or equipment == '-' or equipment == 'no_person':
                return 'None/Unknown'
            equipment_lower = str(equipment).lower()
            if 'belt' in equipment_lower or 'harness' in equipment_lower:
                return 'Seat Belt/Harness'
            elif 'child' in equipment_lower or 'restraint' in equipment_lower:
                return 'Child Restraint'
            elif 'helmet' in equipment_lower:
                return 'Helmet'
            elif 'air bag' in equipment_lower:
                return 'Air Bag'
            else:
                return 'Other'
        
        df['SAFETY_CATEGORY'] = df[safety_column].apply(categorize_safety_equipment)
        
        # Clean person type - keep main types
        def categorize_person_type(person_type: str) -> str:
            if pd.isna(person_type) or person_type == 'no_person':
                return 'Unknown'
            person_lower = str(person_type).lower()
            if person_lower == 'occupant':
                return 'Driver/Passenger'
            elif person_lower in ['pedestrian', 'bicyclist']:
                return person_type.title()
            else:
                return 'Other'
        
        df['PERSON_CATEGORY'] = df[person_type_column].apply(categorize_person_type)
        
        # Filter out unknown/no_person
        df_filtered = df[
            (df['SAFETY_CATEGORY'] != 'None/Unknown') & 
            (df['PERSON_CATEGORY'] != 'Unknown')
        ].copy()
        
        if df_filtered.empty:
            return {'success': False, 'message': 'No valid safety equipment data available'}
        
        # Ensure required columns exist for aggregation
        required_cols = ['NUMBER OF PERSONS INJURED', 'NUMBER OF PERSONS KILLED']
        missing_cols = [col for col in required_cols if col not in df_filtered.columns]
        if missing_cols:
            return {'success': False, 'message': f'Required columns missing: {", ".join(missing_cols)}'}
        
        # Group by safety equipment and person type
        try:
            grouped = df_filtered.groupby(['SAFETY_CATEGORY', 'PERSON_CATEGORY']).agg({
                'NUMBER OF PERSONS INJURED': 'sum',
                'NUMBER OF PERSONS KILLED': 'sum'
            }).reset_index()
            
            # Get total incidents count per group
            incident_counts = df_filtered.groupby(['SAFETY_CATEGORY', 'PERSON_CATEGORY']).size().reset_index(name='total_incidents')
            grouped = grouped.merge(incident_counts, on=['SAFETY_CATEGORY', 'PERSON_CATEGORY'], how='left')
        except Exception as e:
            return {'success': False, 'message': f'Error grouping data: {str(e)}'}
        
        # Calculate rates with division by zero protection
        grouped['injury_rate'] = grouped.apply(
            lambda row: round((row['NUMBER OF PERSONS INJURED'] / row['total_incidents'] * 100), 2) if row['total_incidents'] > 0 else 0.0,
            axis=1
        )
        grouped['fatality_rate'] = grouped.apply(
            lambda row: round((row['NUMBER OF PERSONS KILLED'] / row['total_incidents'] * 100), 2) if row['total_incidents'] > 0 else 0.0,
            axis=1
        )
        
        # Replace any remaining NaN values with 0
        grouped = grouped.fillna(0)
        
        # Convert to records, ensuring no NaN values
        records = []
        for _, row in grouped.iterrows():
            record = {
                'SAFETY_CATEGORY': str(row['SAFETY_CATEGORY']) if pd.notna(row['SAFETY_CATEGORY']) else 'Unknown',
                'PERSON_CATEGORY': str(row['PERSON_CATEGORY']) if pd.notna(row['PERSON_CATEGORY']) else 'Unknown',
                'total_incidents': int(row['total_incidents']) if pd.notna(row['total_incidents']) else 0,
                'NUMBER OF PERSONS INJURED': int(row['NUMBER OF PERSONS INJURED']) if pd.notna(row['NUMBER OF PERSONS INJURED']) else 0,
                'NUMBER OF PERSONS KILLED': int(row['NUMBER OF PERSONS KILLED']) if pd.notna(row['NUMBER OF PERSONS KILLED']) else 0,
                'injury_rate': float(row['injury_rate']) if pd.notna(row['injury_rate']) else 0.0,
                'fatality_rate': float(row['fatality_rate']) if pd.notna(row['fatality_rate']) else 0.0,
            }
            records.append(record)
        
        return {
            'success': True,
            'data': records
        }
    
    def time_of_day_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Eyad Hussein: Does time of day significantly affect frequency or severity of collisions?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find time column - prefer HOUR_OF_DAY if available, otherwise use CRASH TIME
        time_column = None
        hour_column = None
        for col in ['HOUR_OF_DAY', 'HOUR OF DAY', 'hour_of_day']:
            if col in df.columns:
                hour_column = col
                break
        
        if hour_column:
            # Use hour column directly
            df['TIME_PERIOD'] = df[hour_column].apply(self._categorize_time)
        else:
            # Try to parse from CRASH TIME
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
        for col in ['PERSON_SEX', 'PERSON SEX', 'DRIVER GENDER', 'Driver Gender', 'driver_gender', 'GENDER', 'Gender', 'Sex', 'sex']:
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
        
        # Find vehicle type column (since there's no MAKE column, use VEHICLE TYPE CODE)
        make_column = None
        for col in ['VEHICLE TYPE CODE 1', 'VEHICLE_TYPE_CODE_1', 'VEHICLE TYPE CODE', 'VEHICLE MAKE', 'Vehicle Make', 'vehicle_make', 'MAKE', 'Make']:
            if col in df.columns:
                make_column = col
                break
        
        if make_column is None:
            return {'success': False, 'message': 'Vehicle make data not available'}
        
        # Group by vehicle type, get top 20
        # Filter out NaN/None values
        df_filtered = df[df[make_column].notna()]
        make_stats = df_filtered.groupby(make_column).size().reset_index(name='count')
        make_stats = make_stats.sort_values('count', ascending=False).head(20)
        
        # Rename column for frontend compatibility
        make_stats = make_stats.rename(columns={make_column: 'type' if 'TYPE' in make_column.upper() else 'make'})
        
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
        for col in ['PERSON_AGE', 'PERSON AGE', 'AGE', 'Age', 'age']:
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
        Eyad Ibrahim: What vehicle positions are most associated with severe or fatal injuries?
        """
        filters = filters or {}
        df = self._get_filtered_data(filters)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Find position column
        position_column = None
        for col in ['POSITION_IN_VEHICLE', 'POSITION IN VEHICLE', 'VEHICLE POSITION', 'Vehicle Position', 'vehicle_position', 'POSITION', 'Position', 'VEHICLE POSITION CODE 1', 'VEHICLE POSITION CODE 2']:
            if col in df.columns:
                position_column = col
                break
        
        if position_column is None:
            return {'success': False, 'message': 'Vehicle position data not available'}
        
        # Convert categorical to string if needed to avoid issues
        if pd.api.types.is_categorical_dtype(df[position_column]):
            df[position_column] = df[position_column].astype(str)
        
        # Filter out NaN/None/Unknown values
        df_filtered = df[df[position_column].notna()].copy()
        df_filtered = df_filtered[~df_filtered[position_column].isin(['Unknown', 'UNKNOWN', 'unknown', '-', 'nan', '', 'None', 'NONE'])]
        
        if df_filtered.empty:
            return {'success': False, 'message': 'No valid vehicle position data available'}
        
        # Group by vehicle position
        position_stats = df_filtered.groupby(position_column).agg({
            'NUMBER OF PERSONS INJURED': 'sum',
            'NUMBER OF PERSONS KILLED': 'sum'
        }).reset_index()
        
        position_stats['total_collisions'] = df_filtered.groupby(position_column).size().values
        
        # Calculate rates with division by zero protection
        position_stats['severity_rate'] = position_stats.apply(
            lambda row: round((row['NUMBER OF PERSONS KILLED'] / row['total_collisions'] * 100), 2) if row['total_collisions'] > 0 else 0.0,
            axis=1
        )
        position_stats['injury_rate'] = position_stats.apply(
            lambda row: round(((row['NUMBER OF PERSONS INJURED'] + row['NUMBER OF PERSONS KILLED']) / row['total_collisions'] * 100), 2) if row['total_collisions'] > 0 else 0.0,
            axis=1
        )
        
        # Replace any NaN values with 0 (convert to regular columns first if categorical)
        for col in position_stats.columns:
            if pd.api.types.is_categorical_dtype(position_stats[col]):
                position_stats[col] = position_stats[col].astype(str)
        position_stats = position_stats.fillna(0)
        
        position_stats = position_stats.sort_values('severity_rate', ascending=False)
        
        # Rename position column for consistency
        position_stats = position_stats.rename(columns={position_column: 'position'})
        
        # Convert to records, ensuring no NaN values
        records = []
        for _, row in position_stats.iterrows():
            record = {
                'position': str(row['position']) if pd.notna(row['position']) else 'Unknown',
                'total_collisions': int(row['total_collisions']) if pd.notna(row['total_collisions']) else 0,
                'NUMBER OF PERSONS INJURED': int(row['NUMBER OF PERSONS INJURED']) if pd.notna(row['NUMBER OF PERSONS INJURED']) else 0,
                'NUMBER OF PERSONS KILLED': int(row['NUMBER OF PERSONS KILLED']) if pd.notna(row['NUMBER OF PERSONS KILLED']) else 0,
                'severity_rate': float(row['severity_rate']) if pd.notna(row['severity_rate']) else 0.0,
                'injury_rate': float(row['injury_rate']) if pd.notna(row['injury_rate']) else 0.0,
            }
            records.append(record)
        
        return {
            'success': True,
            'vehicle_positions': records
        }

