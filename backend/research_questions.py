"""
Research Questions Module
Handles computation for all research questions
"""

import pandas as pd
from typing import Dict, List, Any, Optional
from data_loader import DataLoader
from query_engine import QueryEngine
import hashlib
import json

class ResearchQuestions:
    """Handles all research question computations"""

    # Column name mapping from old parquet format to database format
    COLUMN_MAP = {
        'NUMBER OF PERSONS INJURED': 'number_persons_injured',
        'NUMBER OF PERSONS KILLED': 'number_persons_killed',
        'NUMBER OF PEDESTRIANS INJURED': 'number_ped_injured',
        'NUMBER OF PEDESTRIANS KILLED': 'number_ped_killed',
        'NUMBER OF CYCLIST INJURED': 'number_cyclist_injured',
        'NUMBER OF CYCLIST KILLED': 'number_cyclist_killed',
        'NUMBER OF MOTORIST INJURED': 'number_motorist_injured',
        'NUMBER OF MOTORIST KILLED': 'number_motorist_killed',
        'DAY OF WEEK': 'day_of_week',
        'DAY_OF_WEEK': 'day_of_week',
        'CRASH DATE': 'crash_date',
        'CRASH_DATETIME': 'crash_datetime',
        'BOROUGH': 'borough',
        'VEHICLE TYPE CODE 1': 'vehicle_type_code1',
        'VEHICLE TYPE CODE 2': 'vehicle_type_code2',
        'CONTRIBUTING FACTOR VEHICLE 1': 'contributing_factor_v1',
        'CONTRIBUTING FACTOR VEHICLE 2': 'contributing_factor_v2',
        'PERSON_SEX': 'person_sex',
        'PERSON_AGE': 'person_age',
        'PERSON_INJURY': 'person_injury',
        'HOUR_OF_DAY': 'hour_of_day',
        'TIME_BUCKET': 'time_bucket',
    }

    def __init__(self, data_loader: DataLoader, query_engine: QueryEngine):
        self.data_loader = data_loader
        self.query_engine = query_engine
        # EXPANDED: Cache all research queries to avoid recomputing (prevents OOM)
        # Cache size limit to prevent memory growth
        self._cache = {}
        self._max_cache_size = 50  # Limit cache to 50 entries

    def _get_column_name(self, old_name: str, df: pd.DataFrame) -> Optional[str]:
        """Get the correct database column name, checking if it exists in the dataframe"""
        # Try direct mapping first
        db_name = self.COLUMN_MAP.get(old_name, old_name.lower().replace(' ', '_'))

        # Check if column exists in dataframe
        if db_name in df.columns:
            return db_name

        # Try to find a similar column (case-insensitive)
        for col in df.columns:
            if col.lower() == db_name.lower() or col.lower() == old_name.lower().replace(' ', '_'):
                return col

        return None

    def _get_filtered_data(self, filters: Dict[str, Any]) -> pd.DataFrame:
        """Get filtered data based on filters - USE SPARINGLY, prefer SQL aggregation"""
        return self.query_engine.apply_filters(filters, limit=10000)  # Reduced limit
    
    def day_of_week_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Hamza: How does the frequency and severity of motor vehicle collisions 
        vary across different days of the week in NYC?
        Uses SQL aggregation for memory efficiency
        """
        filters = filters or {}
        
        # Use SQL aggregation instead of loading all data
        aggregations = {
            'collision_id': 'COUNT',
            'number_persons_injured': 'SUM',
            'number_persons_killed': 'SUM',
            'number_ped_injured': 'SUM',
            'number_ped_killed': 'SUM'
        }
        
        # Aggregate by day_of_week using SQL
        df = self.query_engine.aggregate_by_group(
            filters=filters,
            group_by_columns=['day_of_week'],
            aggregations=aggregations
        )
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Rename columns for consistency
        df = df.rename(columns={
            'collision_id': 'total_collisions',
            'number_persons_injured': 'total_injured',
            'number_persons_killed': 'total_killed'
        })
        
        # Fill missing values
        df['total_collisions'] = df['total_collisions'].fillna(0).astype(int)
        df['total_injured'] = df['total_injured'].fillna(0).astype(int)
        df['total_killed'] = df['total_killed'].fillna(0).astype(int)
        
        # Sort by day order
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        df['day_order'] = df['day_of_week'].map({day: i for i, day in enumerate(day_order)})
        df = df.sort_values('day_order')
        
        return {
            'success': True,
            'data': df[['day_of_week', 'total_collisions', 'total_injured', 'total_killed']].to_dict('records')
        }
    
    def severity_over_years(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Hamza: How has the severity of motor vehicle collisions changed over the years in NYC?
        Uses SQL aggregation for memory efficiency
        """
        filters = filters or {}
        
        # Use SQL aggregation with year extraction
        aggregations = {
            'collision_id': 'COUNT',
            'number_persons_injured': 'SUM',
            'number_persons_killed': 'SUM',
            'number_ped_injured': 'SUM',
            'number_ped_killed': 'SUM'
        }
        
        # Aggregate by year extracted from crash_date
        db = self.query_engine.data_loader.get_db_connection()
        if db is None:
            return {'success': False, 'message': 'Database not connected'}
        
        where_clause, params = self.query_engine._build_where_clause(filters)
        
        query = f"""
            SELECT
                EXTRACT(YEAR FROM crash_date::DATE) as year,
                COUNT(collision_id) as total_collisions,
                SUM(number_persons_injured) as total_injured,
                SUM(number_persons_killed) as total_killed,
                SUM(number_ped_injured) as ped_injured,
                SUM(number_ped_killed) as ped_killed
            FROM collisions
            WHERE {where_clause} AND crash_date IS NOT NULL AND crash_date != ''
            GROUP BY EXTRACT(YEAR FROM crash_date::DATE)
            ORDER BY year
        """
        
        df = self.query_engine._execute_query(query, params)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Convert year to int and fill missing values
        df['year'] = df['year'].astype(int)
        df = df.fillna(0)
        
        return {
            'success': True,
            'data': df.to_dict('records')
        }
    
    def traffic_control_devices_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Amr: How do traffic control devices impact collision outcomes?
        Uses SQL aggregation - uses contributing_factor_v1 as proxy for traffic control
        """
        filters = filters or {}
        
        # Use contributing_factor_v1 as proxy (traffic control column doesn't exist in dataset)
        where_clause, params = self.query_engine._build_where_clause(filters)
        
        query = f"""
            SELECT 
                contributing_factor_v1 as traffic_control,
                COUNT(collision_id) as total_collisions,
                SUM(number_persons_injured) as number_persons_injured,
                SUM(number_persons_killed) as number_persons_killed
            FROM collisions
            WHERE {where_clause} AND contributing_factor_v1 IS NOT NULL 
                AND contributing_factor_v1 NOT IN ('Unspecified', 'unspecified', '', '-')
            GROUP BY contributing_factor_v1
            HAVING COUNT(collision_id) > 0
            ORDER BY total_collisions DESC
            LIMIT 20
        """
        
        df = self.query_engine._execute_query(query, params)
        
        if df.empty:
            return {'success': False, 'message': 'Traffic control data not available'}
        
        df = df.fillna(0)
        df['injury_rate'] = (df['number_persons_injured'] / df['total_collisions'] * 100).round(2)
        df['fatality_rate'] = (df['number_persons_killed'] / df['total_collisions'] * 100).round(2)
        
        return {
            'success': True,
            'data': df.to_dict('records')
        }
    
    def contributing_factors_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
<<<<<<< HEAD
        Amr: How do contributing factors relate to collision severity across different vehicle types?
        Uses SQL aggregation for memory efficiency
        """
        filters = filters or {}
        
        where_clause, params = self.query_engine._build_where_clause(filters)
        
        query = f"""
            SELECT 
                contributing_factor_v1 as factor_category,
                COALESCE(vehicle_type_code1, 'Unknown') as vehicle_category,
                COUNT(collision_id) as total_incidents,
                SUM(number_persons_injured) as number_persons_injured,
                SUM(number_persons_killed) as number_persons_killed
            FROM collisions
            WHERE {where_clause} 
                AND contributing_factor_v1 IS NOT NULL 
                AND contributing_factor_v1 NOT IN ('Unspecified', 'unspecified', '', '-', 'None')
            GROUP BY contributing_factor_v1, COALESCE(vehicle_type_code1, 'Unknown')
            HAVING COUNT(collision_id) > 0
            ORDER BY total_incidents DESC
            LIMIT 50
        """
        
        df = self.query_engine._execute_query(query, params)
        
        if df.empty:
            return {'success': False, 'message': 'Contributing factor data not available'}
        
        df = df.fillna(0)
        df['injury_rate'] = (df['number_persons_injured'] / df['total_incidents'] * 100).round(2)
        df['fatality_rate'] = (df['number_persons_killed'] / df['total_incidents'] * 100).round(2)
        
        # Rename columns for frontend compatibility
        df = df.rename(columns={
            'factor_category': 'FACTOR_CATEGORY',
            'vehicle_category': 'VEHICLE_CATEGORY',
            'total_incidents': 'total_incidents',
            'number_persons_injured': 'NUMBER OF PERSONS INJURED',
            'number_persons_killed': 'NUMBER OF PERSONS KILLED'
        })
        
        return {
            'success': True,
            'data': df.to_dict('records')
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
        Uses SQL aggregation for memory efficiency
        """
        filters = filters or {}
        
        # Use SQL aggregation with time period categorization
        where_clause, params = self.query_engine._build_where_clause(filters)
        
        query = f"""
            SELECT 
                time_period,
                total_collisions,
                number_persons_injured,
                number_persons_killed
            FROM (
                SELECT 
                    CASE 
                        WHEN hour_of_day >= 5 AND hour_of_day < 12 THEN 'Morning'
                        WHEN hour_of_day >= 12 AND hour_of_day < 17 THEN 'Afternoon'
                        WHEN hour_of_day >= 17 AND hour_of_day < 22 THEN 'Evening'
                        ELSE 'Night'
                    END as time_period,
                    COUNT(collision_id) as total_collisions,
                    SUM(number_persons_injured) as number_persons_injured,
                    SUM(number_persons_killed) as number_persons_killed
                FROM collisions
                WHERE {where_clause} AND hour_of_day IS NOT NULL
                GROUP BY 
                    CASE 
                        WHEN hour_of_day >= 5 AND hour_of_day < 12 THEN 'Morning'
                        WHEN hour_of_day >= 12 AND hour_of_day < 17 THEN 'Afternoon'
                        WHEN hour_of_day >= 17 AND hour_of_day < 22 THEN 'Evening'
                        ELSE 'Night'
                    END
            ) subquery
            ORDER BY 
                CASE 
                    WHEN time_period = 'Morning' THEN 1
                    WHEN time_period = 'Afternoon' THEN 2
                    WHEN time_period = 'Evening' THEN 3
                    ELSE 4
                END
        """
        
        df = self.query_engine._execute_query(query, params)
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        df = df.fillna(0)

        # Rename for frontend compatibility
        df = df.rename(columns={
            'time_period': 'TIME_PERIOD',
            'number_persons_injured': 'NUMBER OF PERSONS INJURED',
            'number_persons_killed': 'NUMBER OF PERSONS KILLED'
        })

        return {
            'success': True,
            'data': df.to_dict('records')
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
        Uses SQL aggregation for memory efficiency
        """
        filters = filters or {}
        
        # Use SQL aggregation
        aggregations = {
            'collision_id': 'COUNT',
            'number_persons_injured': 'SUM',
            'number_persons_killed': 'SUM'
        }
        
        df = self.query_engine.aggregate_by_group(
            filters=filters,
            group_by_columns=['borough'],
            aggregations=aggregations
        )
        
        if df.empty:
            return {'success': False, 'message': 'No data available'}
        
        # Rename and calculate rates
        df = df.rename(columns={'collision_id': 'total_collisions'})
        total_all = df['total_collisions'].sum()
        df['collision_rate'] = (df['total_collisions'] / total_all * 100).round(2) if total_all > 0 else 0
        
        df = df.fillna(0).sort_values('total_collisions', ascending=False)
        
        return {
            'success': True,
            'data': df.to_dict('records')
        }
    
    def driver_gender_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Aly Hussam: Is there a significant difference between male and female drivers?
        Uses SQL aggregation for memory efficiency
        """
        filters = filters or {}
        
        # Use SQL aggregation
        aggregations = {
            'collision_id': 'COUNT',
            'number_persons_injured': 'SUM',
            'number_persons_killed': 'SUM'
        }
        
        df = self.query_engine.aggregate_by_group(
            filters=filters,
            group_by_columns=['person_sex'],
            aggregations=aggregations
        )
        
        if df.empty:
            return {'success': False, 'message': 'Driver gender data not available'}

        # Rename and calculate percentages
        df = df.rename(columns={'collision_id': 'total_collisions'})
        total_all = df['total_collisions'].sum()
        df['percentage'] = (df['total_collisions'] / total_all * 100).round(2) if total_all > 0 else 0

        df = df.fillna(0).sort_values('total_collisions', ascending=False)

        return {
            'success': True,
            'data': df.to_dict('records')
        }
    
    def vehicle_makes_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Aly Hussam: Which vehicle makes are most frequently involved in collisions?
        Uses SQL aggregation - uses vehicle_type_code1 (no make column in dataset)
        """
        filters = filters or {}
        
        where_clause, params = self.query_engine._build_where_clause(filters)
        
        query = f"""
            SELECT 
                vehicle_type_code1 as type,
                COUNT(collision_id) as count
            FROM collisions
            WHERE {where_clause} AND vehicle_type_code1 IS NOT NULL
            GROUP BY vehicle_type_code1
            ORDER BY count DESC
            LIMIT 20
        """
        
        df = self.query_engine._execute_query(query, params)
        
        if df.empty:
            return {'success': False, 'message': 'Vehicle make data not available'}
        
        df = df.fillna(0)
        
        return {
            'success': True,
            'data': df.to_dict('records')
        }
    
    def injury_severity_by_age_analysis(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Eyad Ibrahim: How does injury severity vary by age group across different boroughs?
        Uses SQL aggregation for memory efficiency
        """
        filters = filters or {}
        
        where_clause, params = self.query_engine._build_where_clause(filters)
        
        query = f"""
            SELECT 
                borough,
                CASE 
                    WHEN person_age < 18 THEN 'Under 18'
                    WHEN person_age < 30 THEN '18-29'
                    WHEN person_age < 45 THEN '30-44'
                    WHEN person_age < 60 THEN '45-59'
                    WHEN person_age < 75 THEN '60-74'
                    ELSE '75+'
                END as age_group,
                COUNT(collision_id) as total_collisions,
                SUM(number_persons_injured) as number_persons_injured,
                SUM(number_persons_killed) as number_persons_killed
            FROM collisions
            WHERE {where_clause} 
                AND person_age IS NOT NULL 
                AND borough IS NOT NULL
                AND LOWER(borough) != 'unknown'
            GROUP BY borough, 
                CASE 
                    WHEN person_age < 18 THEN 'Under 18'
                    WHEN person_age < 30 THEN '18-29'
                    WHEN person_age < 45 THEN '30-44'
                    WHEN person_age < 60 THEN '45-59'
                    WHEN person_age < 75 THEN '60-74'
                    ELSE '75+'
                END
            ORDER BY borough, age_group
        """
        
        df = self.query_engine._execute_query(query, params)
        
        if df.empty:
            return {'success': False, 'message': 'Age or borough data not available'}

        df = df.fillna(0)

        # Rename for frontend compatibility
        df = df.rename(columns={
            'age_group': 'AGE_GROUP',
            'number_persons_injured': 'NUMBER OF PERSONS INJURED',
            'number_persons_killed': 'NUMBER OF PERSONS KILLED'
        })

        return {
            'success': True,
            'data': df.to_dict('records')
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
        Uses SQL aggregation for memory efficiency
        """
        filters = filters or {}

        where_clause, params = self.query_engine._build_where_clause(filters)

        query = f"""
            SELECT
                position_in_vehicle as position,
                COUNT(collision_id) as total_collisions,
                SUM(number_persons_injured) as number_persons_injured,
                SUM(number_persons_killed) as number_persons_killed
            FROM collisions
            WHERE {where_clause}
                AND position_in_vehicle IS NOT NULL
                AND LOWER(position_in_vehicle) NOT IN ('unknown', 'no_person', 'does not apply', '-', '', 'none')
            GROUP BY position_in_vehicle
            HAVING COUNT(collision_id) > 0
            ORDER BY SUM(number_persons_killed) DESC, COUNT(collision_id) DESC
            LIMIT 20
        """

        df = self.query_engine._execute_query(query, params)

        if df.empty:
            return {'success': False, 'message': 'Vehicle position data not available'}

        df = df.fillna(0)

        # Calculate rates
        df['severity_rate'] = (df['number_persons_killed'] / df['total_collisions'] * 100).round(2)
        df['injury_rate'] = ((df['number_persons_injured'] + df['number_persons_killed']) / df['total_collisions'] * 100).round(2)

        # Rename for frontend compatibility
        df = df.rename(columns={
            'number_persons_injured': 'NUMBER OF PERSONS INJURED',
            'number_persons_killed': 'NUMBER OF PERSONS KILLED'
        })

        return {
            'success': True,
            'vehicle_positions': df.to_dict('records')
        }

