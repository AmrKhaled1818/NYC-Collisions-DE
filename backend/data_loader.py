"""
Data Loading & Management Module
Connects to PostgreSQL database instead of loading Parquet files
"""

import pandas as pd
import os
from typing import Optional
from db_connection import DBConnection

class DataLoader:
    """Handles database connection and provides interface for data access"""
    
    def __init__(self):
        self.db: Optional[DBConnection] = None
        self.df: Optional[pd.DataFrame] = None  # Kept for compatibility, but will be None
        self.original_df: Optional[pd.DataFrame] = None
        self._column_names: Optional[list] = None
    
    def load_data(self, dataset_path: str = None) -> bool:
        """
        Connect to PostgreSQL database
        Args:
            dataset_path: Ignored for PostgreSQL (kept for compatibility)
        Returns:
            True if successful, False otherwise
        """
        try:
            # Initialize database connection
            self.db = DBConnection()
            
            # Test connection
            if not self.db.test_connection():
                raise ConnectionError("Failed to connect to PostgreSQL database")
            
            # Get column names from database
            self._load_column_names()
            
            print("Successfully connected to PostgreSQL database")
            return True
        except Exception as e:
            print(f"Error connecting to database: {str(e)}")
            self.db = None
            return False
    
    def _load_column_names(self):
        """Load column names from database schema"""
        if self.db is None:
            return
        try:
            with self.db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = 'collisions' 
                        ORDER BY ordinal_position
                    """)
                    self._column_names = [row[0] for row in cur.fetchall()]
        except Exception as e:
            print(f"Error loading column names: {e}")
            self._column_names = None
    
    def get_data(self) -> Optional[pd.DataFrame]:
        """
        Get data - returns None for PostgreSQL mode
        Use query_engine methods instead for querying
        """
        return self.df
    
    def get_column_names(self) -> list:
        """Get column names from database"""
        if self._column_names is None:
            self._load_column_names()
        return self._column_names or []
    
    def reset_data(self):
        """Reset - no-op for PostgreSQL mode"""
        pass
    
    def get_db_connection(self) -> Optional[DBConnection]:
        """Get database connection object"""
        return self.db

