"""
Database abstraction layer supporting both SQLite and Azure SQL.
Automatically detects which database to use based on environment variables.
"""
import os
import sqlite3
from dotenv import load_dotenv

load_dotenv()

basedir = os.path.abspath(os.path.dirname(__file__))

AZURE_SQL_SERVER = os.environ.get('AZURE_SQL_SERVER')
AZURE_SQL_DATABASE = os.environ.get('AZURE_SQL_DATABASE')
AZURE_SQL_USERNAME = os.environ.get('AZURE_SQL_USERNAME')
AZURE_SQL_PASSWORD = os.environ.get('AZURE_SQL_PASSWORD')

USE_AZURE_SQL = all([AZURE_SQL_SERVER, AZURE_SQL_DATABASE, AZURE_SQL_USERNAME, AZURE_SQL_PASSWORD])

DATABASE = os.environ.get('DATABASE_PATH', os.path.join(basedir, 'kivu_tech.db'))


class DatabaseRow(dict):
    """Dict subclass that supports both attribute-style and index access like SQLite Row"""
    def __init__(self, data):
        super().__init__(data)
        self._keys = list(data.keys())
    
    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(key)
    
    def __setattr__(self, key, value):
        if key == '_keys':
            super().__setattr__(key, value)
        else:
            self[key] = value
    
    def __getitem__(self, key):
        if isinstance(key, int):
            return super().__getitem__(self._keys[key])
        return super().__getitem__(key)


class SQLiteConnection:
    """SQLite database connection wrapper"""
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
    
    def execute(self, query, params=None):
        if params:
            self.cursor.execute(query, params)
        else:
            self.cursor.execute(query)
        return self.cursor
    
    def fetchone(self):
        row = self.cursor.fetchone()
        return DatabaseRow(dict(row)) if row else None
    
    def fetchall(self):
        rows = self.cursor.fetchall()
        return [DatabaseRow(dict(row)) for row in rows]
    
    def commit(self):
        self.conn.commit()
    
    def close(self):
        self.cursor.close()
        self.conn.close()
    
    def lastrowid(self):
        return self.cursor.lastrowid


class AzureSQLConnection:
    """Azure SQL database connection wrapper using pymssql"""
    def __init__(self):
        import pymssql
        self.conn = pymssql.connect(
            server=AZURE_SQL_SERVER,
            user=AZURE_SQL_USERNAME,
            password=AZURE_SQL_PASSWORD,
            database=AZURE_SQL_DATABASE,
            as_dict=True
        )
        self.cursor = self.conn.cursor()
        self._last_id = None
    
    def execute(self, query, params=None):
        query = self._convert_query(query)
        if params:
            self.cursor.execute(query, params)
        else:
            self.cursor.execute(query)
        return self
    
    def _convert_query(self, query):
        """Convert SQLite-style query to SQL Server syntax"""
        query = query.replace('INTEGER PRIMARY KEY AUTOINCREMENT', 'INT IDENTITY(1,1) PRIMARY KEY')
        query = query.replace('AUTOINCREMENT', '')
        query = query.replace('?', '%s')
        query = query.replace('CURRENT_TIMESTAMP', 'GETDATE()')
        query = query.replace('last_insert_rowid()', 'SCOPE_IDENTITY()')
        query = query.replace('SELECT SCOPE_IDENTITY()', 'SELECT CAST(SCOPE_IDENTITY() AS INT) AS id')
        
        query = query.replace('TIMESTAMP DEFAULT', 'DATETIME DEFAULT')
        query = query.replace('TIMESTAMP)', 'DATETIME)')
        query = query.replace('TIMESTAMP,', 'DATETIME,')
        query = query.replace('TIMESTAMP\n', 'DATETIME\n')
        query = query.replace(' TIMESTAMP', ' DATETIME')
        query = query.replace(' TEXT', ' NVARCHAR(MAX)')
        query = query.replace('(TEXT', '(NVARCHAR(MAX)')
        query = query.replace(' INTEGER', ' INT')
        query = query.replace('(INTEGER', '(INT')
        
        if 'CREATE TABLE IF NOT EXISTS' in query:
            table_name = query.split('CREATE TABLE IF NOT EXISTS')[1].split('(')[0].strip()
            query = f"""
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='{table_name}' AND xtype='U')
            {query.replace('IF NOT EXISTS', '')}
            """
        
        return query
    
    def fetchone(self):
        row = self.cursor.fetchone()
        return DatabaseRow(row) if row else None
    
    def fetchall(self):
        rows = self.cursor.fetchall()
        return [DatabaseRow(row) for row in rows]
    
    def commit(self):
        self.conn.commit()
    
    def close(self):
        self.cursor.close()
        self.conn.close()
    
    def lastrowid(self):
        self.cursor.execute('SELECT CAST(SCOPE_IDENTITY() AS INT) AS id')
        result = self.cursor.fetchone()
        if result:
            return list(result.values())[0] if isinstance(result, dict) else result[0]
        return None


_using_azure = False

class Database:
    """Unified database interface"""
    def __init__(self):
        global _using_azure
        if USE_AZURE_SQL:
            try:
                self._conn = AzureSQLConnection()
                _using_azure = True
            except Exception as e:
                print(f"Warning: Azure SQL connection failed ({e}), falling back to SQLite")
                self._conn = SQLiteConnection(DATABASE)
                _using_azure = False
        else:
            self._conn = SQLiteConnection(DATABASE)
            _using_azure = False
    
    def execute(self, query, params=None):
        self._conn.execute(query, params)
        return self
    
    def fetchone(self):
        return self._conn.fetchone()
    
    def fetchall(self):
        return self._conn.fetchall()
    
    def commit(self):
        self._conn.commit()
    
    def close(self):
        self._conn.close()
    
    def lastrowid(self):
        return self._conn.lastrowid()


def get_db():
    """Get a database connection (compatible with existing code)"""
    return Database()


def is_azure_sql():
    """Check if actually using Azure SQL (not just configured)"""
    return _using_azure


def get_database_type():
    """Get the current database type actually in use"""
    return 'Azure SQL' if _using_azure else 'SQLite'
