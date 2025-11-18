"""
Query Engine Module
Handles filtering and querying using PostgreSQL with SQL aggregation
"""

import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from data_loader import DataLoader
from column_mapper import ColumnMapper
import psycopg2

class QueryEngine:
    """Handles filtering and querying operations using PostgreSQL"""
    
    def __init__(self, data_loader: DataLoader):
        self.data_loader = data_loader
        self.column_mapper: Optional[ColumnMapper] = None
        self._initialize_column_mapper()
    
    def _initialize_column_mapper(self):
        """Initialize column mapper with database column names"""
        # Only initialize if database is connected
        db = self.data_loader.get_db_connection()
        if db is None:
            return
        
        column_names = self.data_loader.get_column_names()
        if column_names:
            self.column_mapper = ColumnMapper(column_names)
    
    def _build_where_clause(self, filters: Dict[str, Any]) -> Tuple[str, List[Any]]:
        """
        Build SQL WHERE clause from filters
        Returns tuple of (WHERE clause string, parameter values)
        """
        conditions = []
        params = []
        
        for filter_key, filter_value in filters.items():
            if filter_value is None or (isinstance(filter_value, list) and len(filter_value) == 0):
                continue
            
            # Map filter key to database column name
            column_name = self._map_filter_to_column(filter_key)
            if column_name is None:
                continue
            
            # Handle special case for year filter
            if filter_key == 'year' and column_name == 'crash_date':
                if isinstance(filter_value, list):
                    # Multiple years
                    year_conditions = []
                    for year in filter_value:
                        year_conditions.append(f"EXTRACT(YEAR FROM {column_name}) = %s")
                        params.append(year)
                    conditions.append(f"({' OR '.join(year_conditions)})")
                elif isinstance(filter_value, dict):
                    # Year range
                    if 'min' in filter_value:
                        conditions.append(f"EXTRACT(YEAR FROM {column_name}) >= %s")
                        params.append(filter_value['min'])
                    if 'max' in filter_value:
                        conditions.append(f"EXTRACT(YEAR FROM {column_name}) <= %s")
                        params.append(filter_value['max'])
                else:
                    # Single year
                    conditions.append(f"EXTRACT(YEAR FROM {column_name}) = %s")
                    params.append(filter_value)
            else:
                # Build condition based on filter value type
                if isinstance(filter_value, list):
                    # Multiple values (IN clause)
                    placeholders = ",".join(["%s"] * len(filter_value))
                    conditions.append(f"{column_name} IN ({placeholders})")
                    params.extend(filter_value)
                elif isinstance(filter_value, dict):
                    # Range filters
                    if 'min' in filter_value:
                        conditions.append(f"{column_name} >= %s")
                        params.append(filter_value['min'])
                    if 'max' in filter_value:
                        conditions.append(f"{column_name} <= %s")
                        params.append(filter_value['max'])
                else:
                    # Single value
                    conditions.append(f"{column_name} = %s")
                    params.append(filter_value)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, params
    
    def _execute_query(self, query: str, params: List[Any] = None) -> pd.DataFrame:
        """Execute SQL query and return as DataFrame"""
        db = self.data_loader.get_db_connection()
        if db is None:
            return pd.DataFrame()
        
        try:
            import warnings
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', category=UserWarning, message='.*SQLAlchemy.*')
                with db.get_connection() as conn:
                    if params:
                        df = pd.read_sql_query(query, conn, params=params)
                    else:
                        df = pd.read_sql_query(query, conn)
                    return df
        except Exception as e:
            print(f"Error executing query: {e}")
            print(f"Query: {query}")
            print(f"Params: {params}")
            return pd.DataFrame()
    
    def aggregate_by_group(self, filters: Dict[str, Any], group_by_columns: List[str], 
                          aggregations: Dict[str, str] = None) -> pd.DataFrame:
        """
        Perform SQL aggregation with GROUP BY - much more memory efficient
        Args:
            filters: Filter criteria
            group_by_columns: List of columns to group by
            aggregations: Dict of {column: aggregation_function}
                e.g., {'number_persons_injured': 'SUM', 'collision_id': 'COUNT'}
        Returns:
            Aggregated DataFrame
        """
        # Ensure database is connected
        db = self.data_loader.get_db_connection()
        if db is None:
            return pd.DataFrame()
        
        if self.column_mapper is None:
            self._initialize_column_mapper()
        
        where_clause, params = self._build_where_clause(filters)
        
        # Map group by columns to database names
        mapped_group_by = []
        for col in group_by_columns:
            mapped_col = self._map_filter_to_column(col) or col
            mapped_group_by.append(mapped_col)
        
        # Build aggregation clause
        if aggregations is None:
            aggregations = {
                'collision_id': 'COUNT',
                'number_persons_injured': 'SUM',
                'number_persons_killed': 'SUM'
            }
        
        agg_clauses = []
        for col, func in aggregations.items():
            mapped_col = self._map_filter_to_column(col) or col
            if mapped_col:
                agg_clauses.append(f"{func}({mapped_col}) as {col}")
        
        # Build query
        group_by_str = ", ".join(mapped_group_by)
        agg_str = ", ".join(agg_clauses)
        
        query = f"""
            SELECT {group_by_str}, {agg_str}
            FROM collisions
            WHERE {where_clause}
            GROUP BY {group_by_str}
            ORDER BY {group_by_str}
        """
        
        return self._execute_query(query, params)
    
    def apply_filters(self, filters: Dict[str, Any], limit: Optional[int] = None) -> pd.DataFrame:
        """
        Apply multiple filters to the dataset using SQL
        WARNING: This loads data into memory - use aggregate_by_group for better performance
        Args:
            filters: Dictionary of filter criteria
            limit: Optional limit on number of rows to return (for memory safety)
        Returns:
            Filtered DataFrame
        """
        # Ensure database is connected and column mapper is initialized
        db = self.data_loader.get_db_connection()
        if db is None:
            return pd.DataFrame()
        
        # Re-initialize column mapper if needed
        if self.column_mapper is None:
            self._initialize_column_mapper()
        
        where_clause, params = self._build_where_clause(filters)
        query = f"SELECT * FROM collisions WHERE {where_clause}"
        
        # Add limit for memory safety (default 100k rows for research queries)
        if limit is None:
            limit = 100000  # Reduced from 1M to 100k
        query += f" LIMIT {limit}"
        
        return self._execute_query(query, params)
    
    def apply_filters_chunked(self, filters: Dict[str, Any], chunk_size: int = 100000, offset: int = 0) -> Tuple[pd.DataFrame, int]:
        """
        Apply filters and return a chunk of results using SQL
        Args:
            filters: Dictionary of filter criteria
            chunk_size: Number of rows to return (default 100k)
            offset: Starting row index (for pagination)
        Returns:
            Tuple of (DataFrame chunk, total count)
        """
        where_clause, params = self._build_where_clause(filters)
        
        # Get total count
        count_query = f"SELECT COUNT(*) FROM collisions WHERE {where_clause}"
        db = self.data_loader.get_db_connection()
        if db is None:
            return pd.DataFrame(), 0
        
        try:
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(count_query, params)
                    total_count = cur.fetchone()[0]
        except Exception as e:
            print(f"Error getting count: {e}")
            return pd.DataFrame(), 0
        
        # Get chunk
        query = f"SELECT * FROM collisions WHERE {where_clause} LIMIT %s OFFSET %s"
        chunk_params = params + [chunk_size, offset]
        chunk_df = self._execute_query(query, chunk_params)
        
        return chunk_df, total_count
    
    def _map_filter_to_column(self, filter_key: str) -> Optional[str]:
        """
        Map filter key to actual database column name
        Uses dynamic column mapper
        """
        if self.column_mapper is None:
            self._initialize_column_mapper()
        
        if self.column_mapper is None:
            return None
        
        # Map filter key to column name
        column_name = self.column_mapper.map_filter_to_column(filter_key)
        
        # Handle special cases
        if filter_key == 'year' and column_name is None:
            # Try to map to crash_date and extract year
            return 'crash_date'
        
        return column_name
    
    def get_filter_options(self) -> Dict[str, List[Any]]:
        """
        Get available values for each filter field using SQL
        Returns dictionary of filter options
        """
        db = self.data_loader.get_db_connection()
        if db is None:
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
            if column_name:
                try:
                    # Get unique values with limit
                    query = f"""
                        SELECT DISTINCT {column_name} 
                        FROM collisions 
                        WHERE {column_name} IS NOT NULL 
                        ORDER BY {column_name} 
                        LIMIT 100
                    """
                    df = self._execute_query(query)
                    if not df.empty:
                        values = df[column_name].dropna().astype(str).tolist()
                        options[filter_key] = sorted([v for v in values if v and v.lower() != 'nan'])
                except Exception as e:
                    print(f"Error getting options for {filter_key}: {e}")
        
        # Get year range
        try:
            query = """
                SELECT 
                    MIN(EXTRACT(YEAR FROM crash_date)) as min_year,
                    MAX(EXTRACT(YEAR FROM crash_date)) as max_year
                FROM collisions
                WHERE crash_date IS NOT NULL
            """
            df = self._execute_query(query)
            if not df.empty and not df['min_year'].isna().all():
                min_year = int(df['min_year'].iloc[0])
                max_year = int(df['max_year'].iloc[0])
                
                # Get available years
                year_query = """
                    SELECT DISTINCT EXTRACT(YEAR FROM crash_date) as year
                    FROM collisions
                    WHERE crash_date IS NOT NULL
                    ORDER BY year
                """
                year_df = self._execute_query(year_query)
                available_years = sorted([int(y) for y in year_df['year'].dropna().tolist()])
                
                options['year'] = {
                    'min': min_year,
                    'max': max_year,
                    'available': available_years
                }
        except Exception as e:
            print(f"Error getting year range: {e}")
        
        # Also return column mappings for debugging/frontend
        if self.column_mapper:
            options['_column_mappings'] = self.column_mapper.get_all_mappings()
        
        return options
