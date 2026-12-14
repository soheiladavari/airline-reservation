import psycopg
from app.config import DB_CONFIG

class DataBaseConnection:
    def __init__(self,DB_CONFIG):
        self.DB_CONFIG=DB_CONFIG

    def __enter__(self):
        self.conn=psycopg.connect(**self.DB_CONFIG)
        
        return self.conn

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.conn.commit()
            else:        
                self.conn.rollback()
            
        finally:
            self.conn.close()
