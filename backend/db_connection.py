"""
PostgreSQL Database Connection Module
Manages database connections and provides connection pooling
Uses DATABASE_URL from environment variables (for Neon, HuggingFace, etc.)
"""
import psycopg2
import os
from typing import Optional
from contextlib import contextmanager
from psycopg2.extras import RealDictCursor

DATABASE_URL = os.getenv("DATABASE_URL")

def get_connection():
    """Get a database connection using DATABASE_URL from environment"""
    if not DATABASE_URL:
        raise Exception("DATABASE_URL not found in environment variables")
    
    try:
        return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    except Exception as e:
        raise Exception(f"Failed to connect to database: {e}")

class DBConnection:
    """Manages PostgreSQL database connections"""
    
    def __init__(self):
        """Initialize with DATABASE_URL from environment"""
        self.database_url = DATABASE_URL
        if not self.database_url:
            raise Exception("DATABASE_URL not found in environment variables")
        self._connection: Optional[psycopg2.extensions.connection] = None
    
    @contextmanager
    def get_connection(self):
        """Get a database connection (context manager)"""
        conn = None
        try:
            conn = psycopg2.connect(self.database_url, cursor_factory=RealDictCursor)
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn:
                conn.close()
    
    def get_cursor(self):
        """Get a cursor from a new connection"""
        conn = psycopg2.connect(self.database_url, cursor_factory=RealDictCursor)
        return conn, conn.cursor()
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                    return True
        except Exception as e:
            print(f"Database connection test failed: {e}")
            return False

