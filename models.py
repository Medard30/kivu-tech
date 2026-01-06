import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from flask_login import UserMixin
from db import get_db, is_azure_sql

load_dotenv()

def init_db():
    db = get_db()
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name TEXT NOT NULL,
            avatar_url TEXT,
            is_developer INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_type TEXT NOT NULL,
            item_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE(user_id, item_type, item_id)
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS threads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT,
            creator_user_id INTEGER NOT NULL,
            category TEXT DEFAULT 'general',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (creator_user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id INTEGER NOT NULL,
            sender_user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (thread_id) REFERENCES threads(id) ON DELETE CASCADE,
            FOREIGN KEY (sender_user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS direct_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            read_status INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS opportunities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            deadline TEXT,
            location TEXT,
            region TEXT DEFAULT 'global',
            apply_url TEXT,
            image_url TEXT,
            featured INTEGER DEFAULT 0,
            published INTEGER DEFAULT 0,
            verified INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            published_at TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            problem TEXT,
            solution TEXT,
            technologies TEXT,
            impact TEXT,
            image_url TEXT,
            demo_url TEXT,
            github_url TEXT,
            published INTEGER DEFAULT 0,
            featured INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT DEFAULT 'programming',
            instructor TEXT DEFAULT 'Kivu Tech',
            duration TEXT,
            level TEXT DEFAULT 'débutant',
            image_url TEXT,
            published INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            duration TEXT,
            video_url TEXT NOT NULL,
            order_num INTEGER DEFAULT 0,
            FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS blog_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            excerpt TEXT,
            content TEXT NOT NULL,
            category TEXT DEFAULT 'technology',
            image_url TEXT,
            read_time INTEGER DEFAULT 5,
            featured INTEGER DEFAULT 0,
            published INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            published_at TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS site_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rating INTEGER NOT NULL,
            comment TEXT,
            page TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS developers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT NOT NULL,
            skills TEXT NOT NULL,
            bio TEXT,
            github_url TEXT,
            linkedin_url TEXT,
            website_url TEXT,
            avatar_url TEXT,
            developer_type TEXT DEFAULT 'junior',
            location TEXT DEFAULT 'Kivu',
            featured INTEGER DEFAULT 0,
            status TEXT DEFAULT 'submitted',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            approved_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    ''')
    
    try:
        db.execute('ALTER TABLE developers ADD COLUMN user_id INTEGER')
    except:
        pass
    
    # Course Topics Tables for Three-Level Navigation
    db.execute('''
        CREATE TABLE IF NOT EXISTS course_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            order_num INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS course_subcategories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            key TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            order_num INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES course_categories(id) ON DELETE CASCADE,
            UNIQUE(category_id, key)
        )
    ''')
    
    db.execute('''
        CREATE TABLE IF NOT EXISTS course_topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subcategory_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            slug TEXT NOT NULL,
            content TEXT,
            video_url TEXT,
            order_num INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (subcategory_id) REFERENCES course_subcategories(id) ON DELETE CASCADE
        )
    ''')
    
    db.commit()
    db.close()

class AdminUser:
    @staticmethod
    def create(username, password):
        db = get_db()
        password_hash = generate_password_hash(password)
        try:
            db.execute('INSERT INTO admin_users (username, password_hash) VALUES (?, ?)',
                      (username, password_hash))
            db.commit()
            return True
        except Exception:
            return False
        finally:
            db.close()
    
    @staticmethod
    def verify(username, password):
        db = get_db()
        user = db.execute('SELECT * FROM admin_users WHERE username = ?', (username,)).fetchone()
        db.close()
        if user and check_password_hash(user['password_hash'], password):
            return dict(user)
        return None
    
    @staticmethod
    def exists():
        db = get_db()
        count = db.execute('SELECT COUNT(*) FROM admin_users').fetchone()[0]
        db.close()
        return count > 0

class Opportunity:
    @staticmethod
    def get_all(published_only=True):
        db = get_db()
        if published_only:
            rows = db.execute('SELECT * FROM opportunities WHERE published = 1 ORDER BY featured DESC, deadline ASC').fetchall()
        else:
            rows = db.execute('SELECT * FROM opportunities ORDER BY created_at DESC').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(id):
        db = get_db()
        row = db.execute('SELECT * FROM opportunities WHERE id = ?', (id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def create(data):
        db = get_db()
        db.execute('''INSERT INTO opportunities 
                     (title, description, category, deadline, location, region, apply_url, image_url, featured, published, verified)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (data['title'], data['description'], data['category'], data.get('deadline', 'Rolling'),
                   data.get('location', ''), data.get('region', 'global'), data.get('apply_url', ''),
                   data.get('image_url', ''), data.get('featured', 0), data.get('published', 0), data.get('verified', 0)))
        db.commit()
        id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return id
    
    @staticmethod
    def update(id, data):
        db = get_db()
        db.execute('''UPDATE opportunities SET 
                     title=?, description=?, category=?, deadline=?, location=?, region=?, 
                     apply_url=?, image_url=?, featured=?, published=?, verified=?
                     WHERE id=?''',
                  (data['title'], data['description'], data['category'], data.get('deadline', 'Rolling'),
                   data.get('location', ''), data.get('region', 'global'), data.get('apply_url', ''),
                   data.get('image_url', ''), data.get('featured', 0), data.get('published', 0),
                   data.get('verified', 0), id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete(id):
        db = get_db()
        db.execute('DELETE FROM opportunities WHERE id = ?', (id,))
        db.commit()
        db.close()
    
    @staticmethod
    def publish(id):
        db = get_db()
        db.execute('UPDATE opportunities SET published = 1, published_at = ? WHERE id = ?',
                  (datetime.now(), id))
        db.commit()
        db.close()
    
    @staticmethod
    def unpublish(id):
        db = get_db()
        db.execute('UPDATE opportunities SET published = 0 WHERE id = ?', (id,))
        db.commit()
        db.close()

class Project:
    @staticmethod
    def get_all(published_only=True):
        db = get_db()
        if published_only:
            rows = db.execute('SELECT * FROM projects WHERE published = 1 ORDER BY featured DESC, created_at DESC').fetchall()
        else:
            rows = db.execute('SELECT * FROM projects ORDER BY created_at DESC').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(id):
        db = get_db()
        row = db.execute('SELECT * FROM projects WHERE id = ?', (id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def create(data):
        db = get_db()
        db.execute('''INSERT INTO projects 
                     (title, description, problem, solution, technologies, impact, image_url, demo_url, github_url, published, featured)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (data['title'], data['description'], data.get('problem', ''), data.get('solution', ''),
                   data.get('technologies', ''), data.get('impact', ''), data.get('image_url', ''),
                   data.get('demo_url', ''), data.get('github_url', ''), data.get('published', 0), data.get('featured', 0)))
        db.commit()
        id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return id
    
    @staticmethod
    def update(id, data):
        db = get_db()
        db.execute('''UPDATE projects SET 
                     title=?, description=?, problem=?, solution=?, technologies=?, impact=?,
                     image_url=?, demo_url=?, github_url=?, published=?, featured=?
                     WHERE id=?''',
                  (data['title'], data['description'], data.get('problem', ''), data.get('solution', ''),
                   data.get('technologies', ''), data.get('impact', ''), data.get('image_url', ''),
                   data.get('demo_url', ''), data.get('github_url', ''), data.get('published', 0),
                   data.get('featured', 0), id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete(id):
        db = get_db()
        db.execute('DELETE FROM projects WHERE id = ?', (id,))
        db.commit()
        db.close()

class Course:
    @staticmethod
    def get_all(published_only=True):
        db = get_db()
        if published_only:
            rows = db.execute('SELECT * FROM courses WHERE published = 1 ORDER BY created_at DESC').fetchall()
        else:
            rows = db.execute('SELECT * FROM courses ORDER BY created_at DESC').fetchall()
        courses = [dict(row) for row in rows]
        for course in courses:
            lessons = db.execute('SELECT * FROM lessons WHERE course_id = ? ORDER BY order_num', (course['id'],)).fetchall()
            course['lessons'] = [dict(l) for l in lessons]
        db.close()
        return courses
    
    @staticmethod
    def get_by_id(id):
        db = get_db()
        row = db.execute('SELECT * FROM courses WHERE id = ?', (id,)).fetchone()
        if row:
            course = dict(row)
            lessons = db.execute('SELECT * FROM lessons WHERE course_id = ? ORDER BY order_num', (id,)).fetchall()
            course['lessons'] = [dict(l) for l in lessons]
            db.close()
            return course
        db.close()
        return None
    
    @staticmethod
    def create(data):
        db = get_db()
        db.execute('''INSERT INTO courses 
                     (title, description, category, instructor, duration, level, image_url, published)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (data['title'], data['description'], data.get('category', 'programming'),
                   data.get('instructor', 'Kivu Tech'), data.get('duration', ''), data.get('level', 'débutant'),
                   data.get('image_url', ''), data.get('published', 0)))
        db.commit()
        id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return id
    
    @staticmethod
    def update(id, data):
        db = get_db()
        db.execute('''UPDATE courses SET 
                     title=?, description=?, category=?, instructor=?, duration=?, level=?, image_url=?, published=?
                     WHERE id=?''',
                  (data['title'], data['description'], data.get('category', 'programming'),
                   data.get('instructor', 'Kivu Tech'), data.get('duration', ''), data.get('level', 'débutant'),
                   data.get('image_url', ''), data.get('published', 0), id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete(id):
        db = get_db()
        db.execute('DELETE FROM lessons WHERE course_id = ?', (id,))
        db.execute('DELETE FROM courses WHERE id = ?', (id,))
        db.commit()
        db.close()
    
    @staticmethod
    def add_lesson(course_id, data):
        db = get_db()
        max_order = db.execute('SELECT COALESCE(MAX(order_num), 0) FROM lessons WHERE course_id = ?', (course_id,)).fetchone()[0]
        db.execute('''INSERT INTO lessons (course_id, title, duration, video_url, order_num)
                     VALUES (?, ?, ?, ?, ?)''',
                  (course_id, data['title'], data.get('duration', ''), data['video_url'], max_order + 1))
        db.commit()
        id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return id
    
    @staticmethod
    def update_lesson(lesson_id, data):
        db = get_db()
        db.execute('UPDATE lessons SET title=?, duration=?, video_url=? WHERE id=?',
                  (data['title'], data.get('duration', ''), data['video_url'], lesson_id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete_lesson(lesson_id):
        db = get_db()
        db.execute('DELETE FROM lessons WHERE id = ?', (lesson_id,))
        db.commit()
        db.close()

class BlogPost:
    @staticmethod
    def get_all(published_only=True):
        db = get_db()
        if published_only:
            rows = db.execute('SELECT * FROM blog_posts WHERE published = 1 ORDER BY featured DESC, published_at DESC').fetchall()
        else:
            rows = db.execute('SELECT * FROM blog_posts ORDER BY created_at DESC').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(id):
        db = get_db()
        row = db.execute('SELECT * FROM blog_posts WHERE id = ?', (id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def get_by_slug(slug):
        db = get_db()
        row = db.execute('SELECT * FROM blog_posts WHERE slug = ?', (slug,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def create(data):
        db = get_db()
        db.execute('''INSERT INTO blog_posts 
                     (slug, title, excerpt, content, category, image_url, read_time, featured, published)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (data['slug'], data['title'], data.get('excerpt', ''), data['content'],
                   data.get('category', 'technology'), data.get('image_url', ''),
                   data.get('read_time', 5), data.get('featured', 0), data.get('published', 0)))
        db.commit()
        id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return id
    
    @staticmethod
    def update(id, data):
        db = get_db()
        db.execute('''UPDATE blog_posts SET 
                     slug=?, title=?, excerpt=?, content=?, category=?, image_url=?, read_time=?, featured=?, published=?
                     WHERE id=?''',
                  (data['slug'], data['title'], data.get('excerpt', ''), data['content'],
                   data.get('category', 'technology'), data.get('image_url', ''),
                   data.get('read_time', 5), data.get('featured', 0), data.get('published', 0), id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete(id):
        db = get_db()
        db.execute('DELETE FROM blog_posts WHERE id = ?', (id,))
        db.commit()
        db.close()
    
    @staticmethod
    def publish(id):
        db = get_db()
        db.execute('UPDATE blog_posts SET published = 1, published_at = ? WHERE id = ?',
                  (datetime.now(), id))
        db.commit()
        db.close()

class SiteContent:
    @staticmethod
    def get(key, default=''):
        db = get_db()
        row = db.execute('SELECT value FROM site_content WHERE key = ?', (key,)).fetchone()
        db.close()
        return row['value'] if row else default
    
    @staticmethod
    def set(key, value):
        db = get_db()
        existing = db.execute('SELECT id FROM site_content WHERE key = ?', (key,)).fetchone()
        if existing:
            db.execute('UPDATE site_content SET value = ?, updated_at = ? WHERE key = ?',
                      (value, datetime.now(), key))
        else:
            db.execute('INSERT INTO site_content (key, value) VALUES (?, ?)', (key, value))
        db.commit()
        db.close()
    
    @staticmethod
    def get_all():
        db = get_db()
        rows = db.execute('SELECT * FROM site_content').fetchall()
        db.close()
        return {row['key']: row['value'] for row in rows}

class Feedback:
    @staticmethod
    def create(rating, comment, page):
        db = get_db()
        db.execute('INSERT INTO feedback (rating, comment, page) VALUES (?, ?, ?)',
                  (rating, comment, page))
        db.commit()
        db.close()
    
    @staticmethod
    def get_all():
        db = get_db()
        rows = db.execute('SELECT * FROM feedback ORDER BY created_at DESC').fetchall()
        db.close()
        return [dict(row) for row in rows]

class Developer:
    @staticmethod
    def get_all(approved_only=True):
        db = get_db()
        if approved_only:
            rows = db.execute('SELECT * FROM developers WHERE status = "approved" ORDER BY featured DESC, approved_at DESC').fetchall()
        else:
            rows = db.execute('SELECT * FROM developers ORDER BY created_at DESC').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(id):
        db = get_db()
        row = db.execute('SELECT * FROM developers WHERE id = ?', (id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def create(data):
        db = get_db()
        db.execute('''INSERT INTO developers 
                     (name, skills, bio, github_url, linkedin_url, website_url, avatar_url, developer_type, location, featured, status)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (data['name'], data['skills'], data.get('bio', ''),
                   data.get('github_url', ''), data.get('linkedin_url', ''), data.get('website_url', ''),
                   data.get('avatar_url', ''), data.get('developer_type', 'junior'),
                   data.get('location', 'Kivu'), data.get('featured', 0), data.get('status', 'submitted')))
        db.commit()
        id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return id
    
    @staticmethod
    def update(id, data):
        db = get_db()
        db.execute('''UPDATE developers SET 
                     name=?, skills=?, bio=?, github_url=?, linkedin_url=?, website_url=?,
                     avatar_url=?, developer_type=?, location=?, featured=?
                     WHERE id=?''',
                  (data['name'], data['skills'], data.get('bio', ''),
                   data.get('github_url', ''), data.get('linkedin_url', ''), data.get('website_url', ''),
                   data.get('avatar_url', ''), data.get('developer_type', 'junior'),
                   data.get('location', 'Kivu'), data.get('featured', 0), id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete(id):
        db = get_db()
        db.execute('DELETE FROM developers WHERE id = ?', (id,))
        db.commit()
        db.close()
    
    @staticmethod
    def approve(id):
        db = get_db()
        db.execute('UPDATE developers SET status = "approved", approved_at = ? WHERE id = ?',
                  (datetime.now(), id))
        db.commit()
        db.close()
    
    @staticmethod
    def reject(id):
        db = get_db()
        db.execute('UPDATE developers SET status = "rejected" WHERE id = ?', (id,))
        db.commit()
        db.close()
    
    @staticmethod
    def get_pending():
        db = get_db()
        rows = db.execute('SELECT * FROM developers WHERE status = "submitted" ORDER BY created_at DESC').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_user_id(user_id):
        db = get_db()
        row = db.execute('SELECT * FROM developers WHERE user_id = ?', (user_id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def link_to_user(developer_id, user_id):
        db = get_db()
        db.execute('UPDATE developers SET user_id = ? WHERE id = ?', (user_id, developer_id))
        db.commit()
        db.close()


class User(UserMixin):
    def __init__(self, id, email, name, avatar_url=None, is_developer=0):
        self.id = id
        self.email = email
        self.name = name
        self.avatar_url = avatar_url
        self.is_developer = is_developer
    
    def get_id(self):
        return str(self.id)
    
    @staticmethod
    def get_by_id(user_id):
        db = get_db()
        row = db.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        db.close()
        if row:
            return User(row['id'], row['email'], row['name'], row['avatar_url'], row['is_developer'])
        return None
    
    @staticmethod
    def get_by_email(email):
        db = get_db()
        row = db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        db.close()
        if row:
            return User(row['id'], row['email'], row['name'], row['avatar_url'], row['is_developer'])
        return None
    
    @staticmethod
    def create(email, password, name):
        db = get_db()
        password_hash = generate_password_hash(password)
        try:
            db.execute('INSERT INTO users (email, password_hash, name) VALUES (?, ?, ?)',
                      (email, password_hash, name))
            db.commit()
            user_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
            db.close()
            return user_id
        except Exception:
            db.close()
            return None
    
    @staticmethod
    def verify(email, password):
        db = get_db()
        row = db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        db.close()
        if row and check_password_hash(row['password_hash'], password):
            return User(row['id'], row['email'], row['name'], row['avatar_url'], row['is_developer'])
        return None
    
    @staticmethod
    def update(user_id, data):
        db = get_db()
        db.execute('UPDATE users SET name=?, avatar_url=?, is_developer=? WHERE id=?',
                  (data.get('name', ''), data.get('avatar_url', ''), data.get('is_developer', 0), user_id))
        db.commit()
        db.close()
    
    @staticmethod
    def update_password(user_id, new_password):
        db = get_db()
        password_hash = generate_password_hash(new_password)
        db.execute('UPDATE users SET password_hash = ? WHERE id = ?', (password_hash, user_id))
        db.commit()
        db.close()
    
    @staticmethod
    def get_all():
        db = get_db()
        rows = db.execute('SELECT id, email, name, avatar_url, is_developer, created_at FROM users ORDER BY created_at DESC').fetchall()
        db.close()
        return [dict(row) for row in rows]


class Favorite:
    @staticmethod
    def add(user_id, item_type, item_id):
        db = get_db()
        try:
            db.execute('INSERT INTO favorites (user_id, item_type, item_id) VALUES (?, ?, ?)',
                      (user_id, item_type, item_id))
            db.commit()
            db.close()
            return True
        except Exception:
            db.close()
            return False
    
    @staticmethod
    def remove(user_id, item_type, item_id):
        db = get_db()
        db.execute('DELETE FROM favorites WHERE user_id=? AND item_type=? AND item_id=?',
                  (user_id, item_type, item_id))
        db.commit()
        db.close()
    
    @staticmethod
    def toggle(user_id, item_type, item_id):
        if Favorite.exists(user_id, item_type, item_id):
            Favorite.remove(user_id, item_type, item_id)
            return False
        else:
            Favorite.add(user_id, item_type, item_id)
            return True
    
    @staticmethod
    def exists(user_id, item_type, item_id):
        db = get_db()
        row = db.execute('SELECT id FROM favorites WHERE user_id=? AND item_type=? AND item_id=?',
                        (user_id, item_type, item_id)).fetchone()
        db.close()
        return row is not None
    
    @staticmethod
    def get_user_favorites(user_id):
        db = get_db()
        rows = db.execute('SELECT * FROM favorites WHERE user_id=? ORDER BY created_at DESC', (user_id,)).fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_user_favorite_ids(user_id, item_type):
        db = get_db()
        rows = db.execute('SELECT item_id FROM favorites WHERE user_id=? AND item_type=?', (user_id, item_type)).fetchall()
        db.close()
        return [row['item_id'] for row in rows]


class Thread:
    @staticmethod
    def create(title, creator_user_id, category='general', content=''):
        db = get_db()
        db.execute('INSERT INTO threads (title, content, creator_user_id, category) VALUES (?, ?, ?, ?)',
                  (title, content, creator_user_id, category))
        db.commit()
        thread_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return thread_id
    
    @staticmethod
    def get_all():
        db = get_db()
        rows = db.execute('''
            SELECT t.*, u.name as creator_name, u.avatar_url as creator_avatar, u.is_developer as creator_is_developer,
                   (SELECT COUNT(*) FROM messages WHERE thread_id = t.id) as message_count,
                   (SELECT MAX(created_at) FROM messages WHERE thread_id = t.id) as last_activity
            FROM threads t
            JOIN users u ON t.creator_user_id = u.id
            ORDER BY COALESCE(last_activity, t.created_at) DESC
        ''').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(thread_id):
        db = get_db()
        row = db.execute('''
            SELECT t.*, u.name as creator_name, u.avatar_url as creator_avatar, u.is_developer as creator_is_developer
            FROM threads t
            JOIN users u ON t.creator_user_id = u.id
            WHERE t.id = ?
        ''', (thread_id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def get_by_category(category):
        db = get_db()
        rows = db.execute('''
            SELECT t.*, u.name as creator_name,
                   (SELECT COUNT(*) FROM messages WHERE thread_id = t.id) as message_count
            FROM threads t
            JOIN users u ON t.creator_user_id = u.id
            WHERE t.category = ?
            ORDER BY t.created_at DESC
        ''', (category,)).fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def delete(thread_id):
        db = get_db()
        db.execute('DELETE FROM messages WHERE thread_id = ?', (thread_id,))
        db.execute('DELETE FROM threads WHERE id = ?', (thread_id,))
        db.commit()
        db.close()


class Message:
    @staticmethod
    def create(thread_id, sender_user_id, content):
        db = get_db()
        db.execute('INSERT INTO messages (thread_id, sender_user_id, content) VALUES (?, ?, ?)',
                  (thread_id, sender_user_id, content))
        db.commit()
        msg_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return msg_id
    
    @staticmethod
    def get_by_thread(thread_id):
        db = get_db()
        rows = db.execute('''
            SELECT m.*, u.name as sender_name, u.avatar_url as sender_avatar, u.is_developer as sender_is_developer
            FROM messages m
            JOIN users u ON m.sender_user_id = u.id
            WHERE m.thread_id = ?
            ORDER BY m.created_at ASC
        ''', (thread_id,)).fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def delete(message_id):
        db = get_db()
        db.execute('DELETE FROM messages WHERE id = ?', (message_id,))
        db.commit()
        db.close()


class DirectMessage:
    @staticmethod
    def send(sender_id, receiver_id, content):
        db = get_db()
        db.execute('INSERT INTO direct_messages (sender_id, receiver_id, content) VALUES (?, ?, ?)',
                  (sender_id, receiver_id, content))
        db.commit()
        msg_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return msg_id
    
    @staticmethod
    def get_conversation(user1_id, user2_id):
        db = get_db()
        rows = db.execute('''
            SELECT dm.*, 
                   s.name as sender_name, s.avatar_url as sender_avatar,
                   r.name as receiver_name, r.avatar_url as receiver_avatar
            FROM direct_messages dm
            JOIN users s ON dm.sender_id = s.id
            JOIN users r ON dm.receiver_id = r.id
            WHERE (dm.sender_id = ? AND dm.receiver_id = ?) OR (dm.sender_id = ? AND dm.receiver_id = ?)
            ORDER BY dm.created_at ASC
        ''', (user1_id, user2_id, user2_id, user1_id)).fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_inbox(user_id):
        db = get_db()
        rows = db.execute('''
            SELECT dm.*, u.name as sender_name, u.avatar_url as sender_avatar
            FROM direct_messages dm
            JOIN users u ON dm.sender_id = u.id
            WHERE dm.receiver_id = ?
            ORDER BY dm.created_at DESC
        ''', (user_id,)).fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_conversations(user_id):
        db = get_db()
        rows = db.execute('''
            SELECT 
                CASE WHEN dm.sender_id = ? THEN dm.receiver_id ELSE dm.sender_id END as other_user_id,
                u.name as other_user_name,
                u.avatar_url as other_user_avatar,
                dm.content as last_message,
                dm.created_at as last_message_time,
                SUM(CASE WHEN dm.receiver_id = ? AND dm.read_status = 0 THEN 1 ELSE 0 END) as unread_count
            FROM direct_messages dm
            JOIN users u ON (CASE WHEN dm.sender_id = ? THEN dm.receiver_id ELSE dm.sender_id END) = u.id
            WHERE dm.sender_id = ? OR dm.receiver_id = ?
            GROUP BY other_user_id
            ORDER BY last_message_time DESC
        ''', (user_id, user_id, user_id, user_id, user_id)).fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def mark_as_read(sender_id, receiver_id):
        db = get_db()
        db.execute('UPDATE direct_messages SET read_status = 1 WHERE sender_id = ? AND receiver_id = ?',
                  (sender_id, receiver_id))
        db.commit()
        db.close()
    
    @staticmethod
    def get_unread_count(user_id):
        db = get_db()
        count = db.execute('SELECT COUNT(*) FROM direct_messages WHERE receiver_id = ? AND read_status = 0',
                          (user_id,)).fetchone()[0]
        db.close()
        return count


class CourseCategory:
    @staticmethod
    def get_all():
        db = get_db()
        rows = db.execute('SELECT * FROM course_categories ORDER BY order_num, id').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(id):
        db = get_db()
        row = db.execute('SELECT * FROM course_categories WHERE id = ?', (id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def get_by_key(key):
        db = get_db()
        row = db.execute('SELECT * FROM course_categories WHERE key = ?', (key,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def create(data):
        db = get_db()
        db.execute('INSERT INTO course_categories (key, name, order_num) VALUES (?, ?, ?)',
                  (data['key'], data['name'], data.get('order_num', 0)))
        db.commit()
        cat_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return cat_id
    
    @staticmethod
    def update(id, data):
        db = get_db()
        db.execute('UPDATE course_categories SET key=?, name=?, order_num=? WHERE id=?',
                  (data['key'], data['name'], data.get('order_num', 0), id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete(id):
        db = get_db()
        db.execute('DELETE FROM course_categories WHERE id = ?', (id,))
        db.commit()
        db.close()
    
    @staticmethod
    def get_with_subcategories():
        db = get_db()
        categories = db.execute('SELECT * FROM course_categories ORDER BY order_num, id').fetchall()
        result = {}
        for cat in categories:
            cat_dict = dict(cat)
            subcats = db.execute('''
                SELECT * FROM course_subcategories WHERE category_id = ? ORDER BY order_num, id
            ''', (cat['id'],)).fetchall()
            cat_dict['subcategories'] = {}
            for subcat in subcats:
                subcat_dict = dict(subcat)
                topics = db.execute('''
                    SELECT * FROM course_topics WHERE subcategory_id = ? ORDER BY order_num, id
                ''', (subcat['id'],)).fetchall()
                subcat_dict['topics'] = [dict(t) for t in topics]
                cat_dict['subcategories'][subcat['key']] = subcat_dict
            result[cat['key']] = cat_dict
        db.close()
        return result


class CourseSubcategory:
    @staticmethod
    def get_all():
        db = get_db()
        rows = db.execute('''
            SELECT cs.*, cc.name as category_name, cc.key as category_key
            FROM course_subcategories cs
            JOIN course_categories cc ON cs.category_id = cc.id
            ORDER BY cc.order_num, cs.order_num, cs.id
        ''').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(id):
        db = get_db()
        row = db.execute('''
            SELECT cs.*, cc.name as category_name, cc.key as category_key
            FROM course_subcategories cs
            JOIN course_categories cc ON cs.category_id = cc.id
            WHERE cs.id = ?
        ''', (id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def get_by_category(category_id):
        db = get_db()
        rows = db.execute('SELECT * FROM course_subcategories WHERE category_id = ? ORDER BY order_num, id',
                         (category_id,)).fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def create(data):
        db = get_db()
        db.execute('''INSERT INTO course_subcategories (category_id, key, name, description, order_num)
                     VALUES (?, ?, ?, ?, ?)''',
                  (data['category_id'], data['key'], data['name'], data.get('description', ''), data.get('order_num', 0)))
        db.commit()
        subcat_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return subcat_id
    
    @staticmethod
    def update(id, data):
        db = get_db()
        db.execute('''UPDATE course_subcategories SET category_id=?, key=?, name=?, description=?, order_num=? WHERE id=?''',
                  (data['category_id'], data['key'], data['name'], data.get('description', ''), data.get('order_num', 0), id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete(id):
        db = get_db()
        db.execute('DELETE FROM course_subcategories WHERE id = ?', (id,))
        db.commit()
        db.close()


class CourseTopic:
    @staticmethod
    def get_all():
        db = get_db()
        rows = db.execute('''
            SELECT ct.*, cs.name as subcategory_name, cs.key as subcategory_key,
                   cc.name as category_name, cc.key as category_key
            FROM course_topics ct
            JOIN course_subcategories cs ON ct.subcategory_id = cs.id
            JOIN course_categories cc ON cs.category_id = cc.id
            ORDER BY cc.order_num, cs.order_num, ct.order_num, ct.id
        ''').fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(id):
        db = get_db()
        row = db.execute('''
            SELECT ct.*, cs.name as subcategory_name, cs.key as subcategory_key,
                   cc.name as category_name, cc.key as category_key
            FROM course_topics ct
            JOIN course_subcategories cs ON ct.subcategory_id = cs.id
            JOIN course_categories cc ON cs.category_id = cc.id
            WHERE ct.id = ?
        ''', (id,)).fetchone()
        db.close()
        return dict(row) if row else None
    
    @staticmethod
    def get_by_subcategory(subcategory_id):
        db = get_db()
        rows = db.execute('SELECT * FROM course_topics WHERE subcategory_id = ? ORDER BY order_num, id',
                         (subcategory_id,)).fetchall()
        db.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def create(data):
        db = get_db()
        db.execute('''INSERT INTO course_topics (subcategory_id, name, slug, content, video_url, order_num)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (data['subcategory_id'], data['name'], data['slug'], data.get('content', ''),
                   data.get('video_url', ''), data.get('order_num', 0)))
        db.commit()
        topic_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        db.close()
        return topic_id
    
    @staticmethod
    def update(id, data):
        db = get_db()
        db.execute('''UPDATE course_topics SET subcategory_id=?, name=?, slug=?, content=?, video_url=?, order_num=? WHERE id=?''',
                  (data['subcategory_id'], data['name'], data['slug'], data.get('content', ''),
                   data.get('video_url', ''), data.get('order_num', 0), id))
        db.commit()
        db.close()
    
    @staticmethod
    def delete(id):
        db = get_db()
        db.execute('DELETE FROM course_topics WHERE id = ?', (id,))
        db.commit()
        db.close()
