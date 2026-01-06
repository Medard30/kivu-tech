"""
Migration script to transfer data from SQLite to Azure SQL.
Run this after setting Azure SQL environment variables.
"""
import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()

basedir = os.path.abspath(os.path.dirname(__file__))
SQLITE_DB = os.path.join(basedir, 'kivu_tech.db')

AZURE_SQL_SERVER = os.environ.get('AZURE_SQL_SERVER')
AZURE_SQL_DATABASE = os.environ.get('AZURE_SQL_DATABASE')
AZURE_SQL_USERNAME = os.environ.get('AZURE_SQL_USERNAME')
AZURE_SQL_PASSWORD = os.environ.get('AZURE_SQL_PASSWORD')

TABLES = [
    'admin_users',
    'users',
    'opportunities',
    'projects',
    'courses',
    'lessons',
    'blog_posts',
    'developers',
    'site_content',
    'feedback',
    'favorites',
    'threads',
    'messages',
    'direct_messages',
    'course_categories',
    'course_subcategories',
    'course_topics'
]


def create_azure_tables(azure_cursor):
    """Create tables in Azure SQL with SQL Server syntax"""
    
    table_definitions = {
        'admin_users': '''
            CREATE TABLE admin_users (
                id INT IDENTITY(1,1) PRIMARY KEY,
                username NVARCHAR(255) UNIQUE NOT NULL,
                password_hash NVARCHAR(500) NOT NULL,
                created_at DATETIME DEFAULT GETDATE()
            )
        ''',
        'users': '''
            CREATE TABLE users (
                id INT IDENTITY(1,1) PRIMARY KEY,
                email NVARCHAR(255) UNIQUE NOT NULL,
                password_hash NVARCHAR(500) NOT NULL,
                name NVARCHAR(255) NOT NULL,
                avatar_url NVARCHAR(500),
                is_developer INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE()
            )
        ''',
        'opportunities': '''
            CREATE TABLE opportunities (
                id INT IDENTITY(1,1) PRIMARY KEY,
                title NVARCHAR(500) NOT NULL,
                description NVARCHAR(MAX) NOT NULL,
                category NVARCHAR(100) NOT NULL,
                deadline NVARCHAR(50),
                location NVARCHAR(255),
                region NVARCHAR(100) DEFAULT 'global',
                apply_url NVARCHAR(500),
                image_url NVARCHAR(500),
                featured INT DEFAULT 0,
                published INT DEFAULT 0,
                verified INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE(),
                published_at DATETIME
            )
        ''',
        'projects': '''
            CREATE TABLE projects (
                id INT IDENTITY(1,1) PRIMARY KEY,
                title NVARCHAR(500) NOT NULL,
                description NVARCHAR(MAX) NOT NULL,
                problem NVARCHAR(MAX),
                solution NVARCHAR(MAX),
                technologies NVARCHAR(500),
                impact NVARCHAR(MAX),
                image_url NVARCHAR(500),
                demo_url NVARCHAR(500),
                github_url NVARCHAR(500),
                published INT DEFAULT 0,
                featured INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE()
            )
        ''',
        'courses': '''
            CREATE TABLE courses (
                id INT IDENTITY(1,1) PRIMARY KEY,
                title NVARCHAR(500) NOT NULL,
                description NVARCHAR(MAX) NOT NULL,
                category NVARCHAR(100) DEFAULT 'programming',
                instructor NVARCHAR(255) DEFAULT 'Kivu Tech',
                duration NVARCHAR(50),
                level NVARCHAR(50) DEFAULT 'debutant',
                image_url NVARCHAR(500),
                published INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE()
            )
        ''',
        'lessons': '''
            CREATE TABLE lessons (
                id INT IDENTITY(1,1) PRIMARY KEY,
                course_id INT NOT NULL,
                title NVARCHAR(500) NOT NULL,
                duration NVARCHAR(50),
                video_url NVARCHAR(500) NOT NULL,
                order_num INT DEFAULT 0,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            )
        ''',
        'blog_posts': '''
            CREATE TABLE blog_posts (
                id INT IDENTITY(1,1) PRIMARY KEY,
                slug NVARCHAR(255) UNIQUE NOT NULL,
                title NVARCHAR(500) NOT NULL,
                excerpt NVARCHAR(MAX),
                content NVARCHAR(MAX) NOT NULL,
                category NVARCHAR(100) DEFAULT 'technology',
                image_url NVARCHAR(500),
                read_time INT DEFAULT 5,
                featured INT DEFAULT 0,
                published INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE(),
                published_at DATETIME
            )
        ''',
        'developers': '''
            CREATE TABLE developers (
                id INT IDENTITY(1,1) PRIMARY KEY,
                user_id INT,
                name NVARCHAR(255) NOT NULL,
                skills NVARCHAR(500) NOT NULL,
                bio NVARCHAR(MAX),
                github_url NVARCHAR(500),
                linkedin_url NVARCHAR(500),
                website_url NVARCHAR(500),
                avatar_url NVARCHAR(500),
                developer_type NVARCHAR(50) DEFAULT 'junior',
                location NVARCHAR(255) DEFAULT 'Kivu',
                featured INT DEFAULT 0,
                status NVARCHAR(50) DEFAULT 'submitted',
                created_at DATETIME DEFAULT GETDATE(),
                approved_at DATETIME,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        ''',
        'site_content': '''
            CREATE TABLE site_content (
                id INT IDENTITY(1,1) PRIMARY KEY,
                [key] NVARCHAR(255) UNIQUE NOT NULL,
                value NVARCHAR(MAX),
                updated_at DATETIME DEFAULT GETDATE()
            )
        ''',
        'feedback': '''
            CREATE TABLE feedback (
                id INT IDENTITY(1,1) PRIMARY KEY,
                rating INT NOT NULL,
                comment NVARCHAR(MAX),
                page NVARCHAR(255),
                created_at DATETIME DEFAULT GETDATE()
            )
        ''',
        'favorites': '''
            CREATE TABLE favorites (
                id INT IDENTITY(1,1) PRIMARY KEY,
                user_id INT NOT NULL,
                item_type NVARCHAR(50) NOT NULL,
                item_id INT NOT NULL,
                created_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT UQ_favorites UNIQUE(user_id, item_type, item_id)
            )
        ''',
        'threads': '''
            CREATE TABLE threads (
                id INT IDENTITY(1,1) PRIMARY KEY,
                title NVARCHAR(500) NOT NULL,
                content NVARCHAR(MAX),
                creator_user_id INT NOT NULL,
                category NVARCHAR(100) DEFAULT 'general',
                created_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (creator_user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''',
        'messages': '''
            CREATE TABLE messages (
                id INT IDENTITY(1,1) PRIMARY KEY,
                thread_id INT NOT NULL,
                sender_user_id INT NOT NULL,
                content NVARCHAR(MAX) NOT NULL,
                created_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (thread_id) REFERENCES threads(id) ON DELETE CASCADE,
                FOREIGN KEY (sender_user_id) REFERENCES users(id)
            )
        ''',
        'direct_messages': '''
            CREATE TABLE direct_messages (
                id INT IDENTITY(1,1) PRIMARY KEY,
                sender_id INT NOT NULL,
                receiver_id INT NOT NULL,
                content NVARCHAR(MAX) NOT NULL,
                read_status INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (sender_id) REFERENCES users(id),
                FOREIGN KEY (receiver_id) REFERENCES users(id)
            )
        ''',
        'course_categories': '''
            CREATE TABLE course_categories (
                id INT IDENTITY(1,1) PRIMARY KEY,
                [key] NVARCHAR(100) UNIQUE NOT NULL,
                name NVARCHAR(255) NOT NULL,
                order_num INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE()
            )
        ''',
        'course_subcategories': '''
            CREATE TABLE course_subcategories (
                id INT IDENTITY(1,1) PRIMARY KEY,
                category_id INT NOT NULL,
                [key] NVARCHAR(100) NOT NULL,
                name NVARCHAR(255) NOT NULL,
                description NVARCHAR(MAX),
                order_num INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (category_id) REFERENCES course_categories(id) ON DELETE CASCADE,
                CONSTRAINT UQ_subcategories UNIQUE(category_id, [key])
            )
        ''',
        'course_topics': '''
            CREATE TABLE course_topics (
                id INT IDENTITY(1,1) PRIMARY KEY,
                subcategory_id INT NOT NULL,
                name NVARCHAR(255) NOT NULL,
                slug NVARCHAR(255) NOT NULL,
                content NVARCHAR(MAX),
                video_url NVARCHAR(500),
                order_num INT DEFAULT 0,
                created_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (subcategory_id) REFERENCES course_subcategories(id) ON DELETE CASCADE
            )
        '''
    }
    
    for table in TABLES:
        azure_cursor.execute(f"IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='{table}' AND xtype='U') BEGIN {table_definitions[table]} END")
    
    azure_cursor.connection.commit()
    print("Azure SQL tables created successfully")


def migrate_table(sqlite_conn, azure_cursor, table_name):
    """Migrate data from SQLite table to Azure SQL"""
    try:
        sqlite_cursor = sqlite_conn.cursor()
        sqlite_cursor.execute(f"SELECT * FROM {table_name}")
        rows = sqlite_cursor.fetchall()
        
        if not rows:
            print(f"  {table_name}: No data to migrate")
            return 0
        
        columns = [description[0] for description in sqlite_cursor.description]
        
        columns_filtered = [c for c in columns if c != 'id']
        
        placeholders = ', '.join(['%s'] * len(columns_filtered))
        cols_str = ', '.join([f'[{c}]' if c in ['key'] else c for c in columns_filtered])
        
        insert_sql = f"INSERT INTO {table_name} ({cols_str}) VALUES ({placeholders})"
        
        count = 0
        for row in rows:
            row_dict = dict(zip(columns, row))
            values = [row_dict[c] for c in columns_filtered]
            try:
                azure_cursor.execute(insert_sql, tuple(values))
                count += 1
            except Exception as e:
                print(f"  Error inserting row in {table_name}: {e}")
        
        azure_cursor.connection.commit()
        print(f"  {table_name}: Migrated {count} rows")
        return count
    except Exception as e:
        print(f"  Error migrating {table_name}: {e}")
        return 0


def run_migration():
    """Run the full migration from SQLite to Azure SQL"""
    if not all([AZURE_SQL_SERVER, AZURE_SQL_DATABASE, AZURE_SQL_USERNAME, AZURE_SQL_PASSWORD]):
        print("Error: Azure SQL credentials not set.")
        print("Please set the following environment variables:")
        print("  AZURE_SQL_SERVER")
        print("  AZURE_SQL_DATABASE")
        print("  AZURE_SQL_USERNAME")
        print("  AZURE_SQL_PASSWORD")
        return False
    
    if not os.path.exists(SQLITE_DB):
        print(f"Error: SQLite database not found at {SQLITE_DB}")
        return False
    
    print(f"Connecting to Azure SQL: {AZURE_SQL_SERVER}/{AZURE_SQL_DATABASE}")
    
    try:
        import pymssql
        azure_conn = pymssql.connect(
            server=AZURE_SQL_SERVER,
            user=AZURE_SQL_USERNAME,
            password=AZURE_SQL_PASSWORD,
            database=AZURE_SQL_DATABASE
        )
        azure_cursor = azure_conn.cursor()
        print("Connected to Azure SQL")
    except Exception as e:
        print(f"Error connecting to Azure SQL: {e}")
        return False
    
    sqlite_conn = sqlite3.connect(SQLITE_DB)
    sqlite_conn.row_factory = sqlite3.Row
    print(f"Connected to SQLite: {SQLITE_DB}")
    
    print("\nCreating Azure SQL tables...")
    create_azure_tables(azure_cursor)
    
    print("\nMigrating data...")
    total_migrated = 0
    for table in TABLES:
        total_migrated += migrate_table(sqlite_conn, azure_cursor, table)
    
    sqlite_conn.close()
    azure_conn.close()
    
    print(f"\nMigration complete! Total rows migrated: {total_migrated}")
    return True


if __name__ == '__main__':
    run_migration()
