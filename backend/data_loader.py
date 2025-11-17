"""
Data Loading & Management Module
Loads CSV data at server start and caches in memory
"""

import pandas as pd
import os
from typing import Optional

class DataLoader:
    """Handles loading and caching of CSV data"""
    
    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.original_df: Optional[pd.DataFrame] = None
    
    def load_data(self, csv_path: str) -> bool:
        """
        Load CSV data from file path
        Args:
            csv_path: Path to the CSV file
        Returns:
            True if successful, False otherwise
        """
        try:
            if not os.path.exists(csv_path):
                raise FileNotFoundError(f"Dataset not found at {csv_path}")
            
            # Load CSV with error handling
            self.df = pd.read_csv(csv_path, low_memory=False)
            self.original_df = self.df.copy()
            
            # Clean and preprocess data
            self._preprocess_data()
            
            print(f"Successfully loaded {len(self.df)} records from {csv_path}")
            return True
        except Exception as e:
            print(f"Error loading data: {str(e)}")
            self.df = None
            self.original_df = None
            return False
    
    def _preprocess_data(self):
        """Preprocess and clean the loaded data"""
        if self.df is None:
            return
        
        # Convert date columns if they exist
        date_columns = ['CRASH DATE', 'Crash Date', 'DATE', 'Date']
        for col in date_columns:
            if col in self.df.columns:
                try:
                    self.df[col] = pd.to_datetime(self.df[col], errors='coerce')
                    # Extract year if needed
                    if 'YEAR' not in self.df.columns:
                        self.df['YEAR'] = self.df[col].dt.year
                except:
                    pass
        
        # Standardize column names (handle case variations)
        self.df.columns = self.df.columns.str.strip()
        
        # Fill NaN values in key columns
        key_columns = ['BOROUGH', 'Borough', 'VEHICLE TYPE', 'Vehicle Type']
        for col in key_columns:
            if col in self.df.columns:
                self.df[col] = self.df[col].fillna('Unknown')
    
    def get_data(self) -> Optional[pd.DataFrame]:
        """Get the loaded dataframe"""
        return self.df
    
    def reset_data(self):
        """Reset to original data"""
        if self.original_df is not None:
            self.df = self.original_df.copy()
            self._preprocess_data()

