"""
PostgreSQL Database Connection Module
Manages database connections and provides connection pooling
"""
import psycopg2
import os
from typing import Optional
from contextlib import contextmanager

class DBConnection:
    """Manages PostgreSQL database connections"""
    
    def __init__(self, dbname: str = "collisions_db", user: Optional[str] = None, 
                 password: Optional[str] = None, host: str = "localhost", port: int = 5432):
        self.dbname = dbname
        self.user = user or os.environ.get('USER', 'postgres')
        self.password = password
        self.host = host
        self.port = port
        self._connection: Optional[psycopg2.extensions.connection] = None
    
    def get_connection_string(self) -> str:
        """Build connection string"""
        # Use local socket connection (peer authentication) - more reliable
        conn_parts = [f"dbname={self.dbname}", f"user={self.user}"]
        # Only add host/port if explicitly provided and not localhost
        if self.password:
            conn_parts.append(f"password={self.password}")
        return " ".join(conn_parts)
    
    @contextmanager
    def get_connection(self):
        """Get a database connection (context manager)"""
        conn = None
        try:
            conn = psycopg2.connect(self.get_connection_string())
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
        conn = psycopg2.connect(self.get_connection_string())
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

