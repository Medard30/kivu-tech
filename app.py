from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime, date
from functools import wraps
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import os
import re
import secrets
import random
import uuid

# Load environment variables from .env file
load_dotenv()

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_uploaded_image(file):
    if file and file.filename and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(UPLOAD_FOLDER, unique_filename)
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        file.save(filepath)
        return f"/static/uploads/{unique_filename}"
    return None

from models import (
    init_db, get_db, AdminUser, Opportunity, Project, Course, 
    BlogPost, SiteContent, Feedback, Developer, User, Favorite, 
    Thread, Message, DirectMessage, CourseCategory, CourseSubcategory, CourseTopic
)

app = Flask(__name__)

SESSION_SECRET = os.environ.get('SESSION_SECRET')
if not SESSION_SECRET:
    raise ValueError("SESSION_SECRET environment variable is required. Please set it in your .env file.")
app.secret_key = SESSION_SECRET

ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')

if not ADMIN_USERNAME or not ADMIN_PASSWORD:
    raise ValueError("ADMIN_USERNAME and ADMIN_PASSWORD environment variables are required. Please set them in your .env file.")

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'user_login'
login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.get_by_id(int(user_id))

init_db()

if not AdminUser.exists():
    AdminUser.create(ADMIN_USERNAME, ADMIN_PASSWORD)

# Course Topics Structure for Three-Level Navigation
COURSE_TOPICS = {
    "math": {
        "name": "Mathématiques",
        "subcategories": {
            "algebra1": {
                "name": "Algèbre I",
                "description": "Les fondamentaux de l'algèbre pour débutants",
                "topics": [
                    {"name": "Order of Operations", "slug": "order-of-operations"},
                    {"name": "Real Numbers", "slug": "real-numbers"},
                    {"name": "Integers", "slug": "integers"},
                    {"name": "Consecutive Integers", "slug": "consecutive-integers"},
                    {"name": "Linear Equations", "slug": "linear-equations"},
                    {"name": "Inequalities", "slug": "inequalities"},
                    {"name": "Word Problems", "slug": "word-problems"},
                    {"name": "Chapter Test", "slug": "chapter-test"}
                ]
            },
            "algebra2": {
                "name": "Algèbre II",
                "description": "Concepts avancés d'algèbre",
                "topics": [
                    {"name": "Polynomials", "slug": "polynomials"},
                    {"name": "Factoring", "slug": "factoring"},
                    {"name": "Quadratic Equations", "slug": "quadratic-equations"},
                    {"name": "Systems of Equations", "slug": "systems-of-equations"},
                    {"name": "Functions", "slug": "functions"}
                ]
            },
            "trigonometry": {
                "name": "Trigonométrie",
                "description": "Étude des triangles et fonctions trigonométriques",
                "topics": [
                    {"name": "Angles", "slug": "angles"},
                    {"name": "Right Triangles", "slug": "right-triangles"},
                    {"name": "Sine, Cosine, Tangent", "slug": "sine-cosine-tangent"},
                    {"name": "Unit Circle", "slug": "unit-circle"},
                    {"name": "Trigonometric Identities", "slug": "trigonometric-identities"}
                ]
            },
            "calculus": {
                "name": "Calcul",
                "description": "Introduction au calcul différentiel et intégral",
                "topics": [
                    {"name": "Limits", "slug": "limits"},
                    {"name": "Derivatives", "slug": "derivatives"},
                    {"name": "Integrals", "slug": "integrals"},
                    {"name": "Applications", "slug": "applications"}
                ]
            }
        }
    },
    "programming": {
        "name": "Programmation",
        "subcategories": {
            "python": {
                "name": "Python",
                "description": "Apprendre Python de zéro",
                "topics": [
                    {"name": "Introduction to Python", "slug": "introduction"},
                    {"name": "Variables & Data Types", "slug": "variables-data-types"},
                    {"name": "Control Flow", "slug": "control-flow"},
                    {"name": "Functions", "slug": "functions"},
                    {"name": "Lists & Dictionaries", "slug": "lists-dictionaries"},
                    {"name": "Object-Oriented Programming", "slug": "oop"}
                ]
            },
            "javascript": {
                "name": "JavaScript",
                "description": "Développement web avec JavaScript",
                "topics": [
                    {"name": "JavaScript Basics", "slug": "basics"},
                    {"name": "DOM Manipulation", "slug": "dom"},
                    {"name": "Events", "slug": "events"},
                    {"name": "Async Programming", "slug": "async"}
                ]
            },
            "web": {
                "name": "Développement Web",
                "description": "HTML, CSS et développement frontend",
                "topics": [
                    {"name": "HTML Fundamentals", "slug": "html"},
                    {"name": "CSS Styling", "slug": "css"},
                    {"name": "Responsive Design", "slug": "responsive"},
                    {"name": "Flexbox & Grid", "slug": "flexbox-grid"}
                ]
            }
        }
    }
}

def is_deadline_passed(deadline):
    if not deadline or deadline.lower() in ['rolling', 'open', 'ouvert', 'continu']:
        return False
    try:
        deadline_date = datetime.strptime(deadline, '%Y-%m-%d').date()
        return deadline_date < date.today()
    except ValueError:
        return False

def relative_time(timestamp_str, lang='fr'):
    """Convert ISO timestamp to relative time like 'il y a 5 minutes'"""
    if not timestamp_str:
        return ''
    try:
        if isinstance(timestamp_str, str):
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00').split('+')[0])
        else:
            dt = timestamp_str
        now = datetime.now()
        diff = now - dt
        seconds = diff.total_seconds()
        
        if seconds < 60:
            return "à l'instant" if lang == 'fr' else 'just now'
        elif seconds < 3600:
            mins = int(seconds // 60)
            if lang == 'fr':
                return f"il y a {mins} minute{'s' if mins > 1 else ''}"
            return f"{mins} minute{'s' if mins > 1 else ''} ago"
        elif seconds < 86400:
            hours = int(seconds // 3600)
            if lang == 'fr':
                return f"il y a {hours} heure{'s' if hours > 1 else ''}"
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif seconds < 604800:
            days = int(seconds // 86400)
            if lang == 'fr':
                return f"il y a {days} jour{'s' if days > 1 else ''}"
            return f"{days} day{'s' if days > 1 else ''} ago"
        elif seconds < 2592000:
            weeks = int(seconds // 604800)
            if lang == 'fr':
                return f"il y a {weeks} semaine{'s' if weeks > 1 else ''}"
            return f"{weeks} week{'s' if weeks > 1 else ''} ago"
        else:
            months = int(seconds // 2592000)
            if lang == 'fr':
                return f"il y a {months} mois"
            return f"{months} month{'s' if months > 1 else ''} ago"
    except:
        return timestamp_str[:10] if timestamp_str else ''

def format_deadline(deadline, lang='fr'):
    if not deadline or deadline.lower() in ['rolling', 'open', 'ouvert', 'continu']:
        if lang == 'fr':
            return 'En continu'
        elif lang == 'sw':
            return 'Inaendelea'
        else:
            return 'Rolling'
    try:
        deadline_date = datetime.strptime(deadline, '%Y-%m-%d')
        months_fr = ['', 'janvier', 'février', 'mars', 'avril', 'mai', 'juin', 
                     'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
        months_en = ['', 'January', 'February', 'March', 'April', 'May', 'June',
                     'July', 'August', 'September', 'October', 'November', 'December']
        months_sw = ['', 'Januari', 'Februari', 'Machi', 'Aprili', 'Mei', 'Juni',
                     'Julai', 'Agosti', 'Septemba', 'Oktoba', 'Novemba', 'Desemba']
        
        day = deadline_date.day
        month = deadline_date.month
        year = deadline_date.year
        
        if lang == 'fr':
            return f"{day} {months_fr[month]} {year}"
        elif lang == 'sw':
            return f"{day} {months_sw[month]} {year}"
        else:
            return f"{months_en[month]} {day}, {year}"
    except ValueError:
        return deadline

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

def generate_csrf_token():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(32)
    return session['csrf_token']

def validate_csrf():
    token = request.form.get('csrf_token', '')
    if not token or token != session.get('csrf_token'):
        flash('Session expirée. Veuillez réessayer.', 'error')
        return False
    return True

app.jinja_env.globals['csrf_token'] = generate_csrf_token
app.jinja_env.globals['relative_time'] = relative_time

def sanitize_input(text):
    if not text:
        return text
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)
    return text

TRANSLATIONS = {
    'fr': {
        'nav_home': 'Accueil', 'nav_about': 'À propos', 'nav_portfolio': 'Portfolio',
        'nav_opportunities': 'Opportunités', 'nav_learn': 'Apprendre', 'nav_blog': 'Blog',
        'nav_book': 'Réserver', 'nav_contact': 'Contact', 'nav_login': 'Connexion',
        'hero_title': 'Développeur | Connecteur de Jeunes | Éducateur',
        'hero_subtitle': 'Connecter les jeunes africains aux opportunités mondiales',
        'hero_cta': 'Découvrir les opportunités',
        'hero_cta2': 'Commencer à apprendre',
        'hero_cta_portfolio': 'Voir Mon Travail',
        'hero_roles': 'Développeur | Connecteur Jeunesse | Éducateur',
        'hero_title_line1': 'Connecter les Jeunes au',
        'hero_title_line2': 'Savoir, Opportunités & Compétences',
        'cta_opportunities': 'Découvrir les opportunités', 'cta_learn': 'Commencer à apprendre',
        'suggest_opportunity': 'Proposer une opportunité',
        'featured_opportunities': 'Opportunités en Vedette', 'view_all': 'Voir tout',
        'apply_now': 'Postuler', 'deadline': 'Date limite', 'location': 'Lieu',
        'all_categories': 'Toutes', 'scholarship': 'Bourse', 'fellowship': 'Fellowship',
        'program': 'Programme', 'hackathon': 'Hackathon', 'internship': 'Stage',
        'section_projects': 'PROJETS', 'recent_projects': 'Projets Récents',
        'section_opportunities': 'OPPORTUNITÉS', 'section_courses': 'COURS',
        'section_blog': 'BLOG', 'latest_articles': 'Derniers Articles',
        'view_live': 'Voir', 'read_more': 'Lire la suite', 'read_time': 'min de lecture',
        'free_courses': 'Cours Gratuits', 'lessons': 'leçons',
        'about_title': 'Fariji B Medard',
        'about_description': 'Développeur passionné basé à Bukavu, en République Démocratique du Congo. Je crée des solutions technologiques et connecte les jeunes aux opportunités mondiales.',
        'about_mission': 'Je crois que chaque jeune mérite d\'avoir accès aux opportunités mondiales, peu importe où il se trouve. C\'est pourquoi je partage des ressources, crée du contenu éducatif gratuit, et offre du mentorat.',
        'book_session': 'Réserver une session',
        'contact_title': 'Me Contacter',
        'contact_name': 'Nom', 'contact_email': 'Email', 'contact_message': 'Message',
        'contact_send': 'Envoyer le message',
        'email_placeholder': 'votre@email.com',
        'footer_text': 'Connecter les jeunes africains aux opportunités mondiales à travers la technologie et l\'éducation.',
        'footer_rights': 'Tous droits réservés',
        'quick_links': 'LIENS RAPIDES',
        'connect': 'CONNECTER',
        'all_rights': 'Tous droits réservés.',
        'made_with_love': 'Fait avec amour en Afrique de l\'Est',
        'verified_badge': 'Vérifié par Ubuntu Initiative',
    },
    'en': {
        'nav_home': 'Home', 'nav_about': 'About', 'nav_portfolio': 'Portfolio',
        'nav_opportunities': 'Opportunities', 'nav_learn': 'Learn', 'nav_blog': 'Blog',
        'nav_book': 'Book', 'nav_contact': 'Contact', 'nav_login': 'Login',
        'hero_title': 'Developer | Youth Connector | Educator',
        'hero_subtitle': 'Connecting African youth to global opportunities',
        'hero_cta': 'Discover opportunities',
        'hero_cta2': 'Start learning',
        'hero_cta_portfolio': 'View My Work',
        'hero_roles': 'Developer | Youth Connector | Educator',
        'hero_title_line1': 'Connecting Youth to',
        'hero_title_line2': 'Knowledge, Opportunities & Skills',
        'cta_opportunities': 'Discover opportunities', 'cta_learn': 'Start learning',
        'suggest_opportunity': 'Suggest an opportunity',
        'featured_opportunities': 'Featured Opportunities', 'view_all': 'View all',
        'apply_now': 'Apply Now', 'deadline': 'Deadline', 'location': 'Location',
        'all_categories': 'All', 'scholarship': 'Scholarship', 'fellowship': 'Fellowship',
        'program': 'Program', 'hackathon': 'Hackathon', 'internship': 'Internship',
        'section_projects': 'PROJECTS', 'recent_projects': 'Recent Projects',
        'section_opportunities': 'OPPORTUNITIES', 'section_courses': 'COURSES',
        'section_blog': 'BLOG', 'latest_articles': 'Latest Articles',
        'view_live': 'View', 'read_more': 'Read more', 'read_time': 'min read',
        'free_courses': 'Free Courses', 'lessons': 'lessons',
        'about_title': 'Fariji B Medard',
        'about_description': 'Passionate developer based in Bukavu, Democratic Republic of Congo. I create tech solutions and connect youth to global opportunities.',
        'about_mission': 'I believe every young person deserves access to global opportunities, no matter where they are. That\'s why I share resources, create free educational content, and offer mentorship.',
        'book_session': 'Book a session',
        'contact_title': 'Contact Me',
        'contact_name': 'Name', 'contact_email': 'Email', 'contact_message': 'Message',
        'contact_send': 'Send message',
        'email_placeholder': 'your@email.com',
        'footer_text': 'Connecting African youth to global opportunities through technology and education.',
        'footer_rights': 'All rights reserved',
        'quick_links': 'QUICK LINKS',
        'connect': 'CONNECT',
        'all_rights': 'All rights reserved.',
        'made_with_love': 'Made with love in East Africa',
        'verified_badge': 'Verified by Ubuntu Initiative',
    },
    'sw': {
        'nav_home': 'Nyumbani', 'nav_about': 'Kuhusu', 'nav_portfolio': 'Kazi',
        'nav_opportunities': 'Fursa', 'nav_learn': 'Jifunze', 'nav_blog': 'Blogu',
        'nav_book': 'Hifadhi', 'nav_contact': 'Wasiliana', 'nav_login': 'Ingia',
        'hero_title': 'Msanidi | Muunganishaji wa Vijana | Mwalimu',
        'hero_subtitle': 'Kuunganisha vijana wa Afrika na fursa za kimataifa',
        'hero_cta': 'Gundua fursa',
        'hero_cta2': 'Anza kujifunza',
        'hero_cta_portfolio': 'Ona Kazi Yangu',
        'hero_roles': 'Msanidi | Muunganishaji wa Vijana | Mwalimu',
        'hero_title_line1': 'Kuunganisha Vijana na',
        'hero_title_line2': 'Maarifa, Fursa na Ujuzi',
        'cta_opportunities': 'Gundua fursa', 'cta_learn': 'Anza kujifunza',
        'suggest_opportunity': 'Pendekeza fursa',
        'featured_opportunities': 'Fursa Zilizoangaziwa', 'view_all': 'Ona zote',
        'apply_now': 'Omba Sasa', 'deadline': 'Tarehe ya mwisho', 'location': 'Mahali',
        'all_categories': 'Zote', 'scholarship': 'Udhamini', 'fellowship': 'Ushirika',
        'program': 'Programu', 'hackathon': 'Hackathon', 'internship': 'Mafunzo',
        'section_projects': 'MIRADI', 'recent_projects': 'Miradi ya Hivi Karibuni',
        'section_opportunities': 'FURSA', 'section_courses': 'KOZI',
        'section_blog': 'BLOGU', 'latest_articles': 'Makala Mapya',
        'view_live': 'Ona', 'read_more': 'Soma zaidi', 'read_time': 'dakika kusoma',
        'free_courses': 'Kozi Bila Malipo', 'lessons': 'masomo',
        'about_title': 'Fariji B Medard',
        'about_description': 'Msanidi hodari anayeishi Bukavu, Jamhuri ya Kidemokrasia ya Kongo. Ninaunda suluhisho za teknolojia na kuunganisha vijana na fursa za kimataifa.',
        'about_mission': 'Ninaamini kila kijana anastahili kupata fursa za kimataifa, popote alipo. Ndiyo maana ninashiriki rasilimali, ninaunda maudhui ya elimu bila malipo, na kutoa ushauri.',
        'book_session': 'Hifadhi kikao',
        'contact_title': 'Wasiliana Nami',
        'contact_name': 'Jina', 'contact_email': 'Barua pepe', 'contact_message': 'Ujumbe',
        'contact_send': 'Tuma ujumbe',
        'email_placeholder': 'yako@email.com',
        'footer_text': 'Kuunganisha vijana wa Afrika na fursa za kimataifa kupitia teknolojia na elimu.',
        'footer_rights': 'Haki zote zimehifadhiwa',
        'quick_links': 'VIUNGO VYA HARAKA',
        'connect': 'UNGANISHA',
        'all_rights': 'Haki zote zimehifadhiwa.',
        'made_with_love': 'Imetengenezwa kwa upendo Afrika Mashariki',
        'verified_badge': 'Imethibitishwa na Ubuntu Initiative',
    }
}

@app.context_processor
def inject_globals():
    lang = session.get('lang', 'fr')
    theme = session.get('theme', 'light')
    translations = TRANSLATIONS.get(lang, TRANSLATIONS['fr'])
    
    def t(key):
        return translations.get(key, key)
    
    content = SiteContent.get_all()
    admin_email = content.get('admin_email', 'admin@kivutech.com')
    
    unread_messages = 0
    if current_user.is_authenticated:
        unread_messages = DirectMessage.get_unread_count(current_user.id)
    
    return dict(lang=lang, theme=theme, t=t, current_year=datetime.now().year, 
                format_deadline=format_deadline, admin_email=admin_email, site_content=content,
                unread_messages=unread_messages)

@app.route('/set-lang/<lang>')
def set_lang(lang):
    if lang in ['fr', 'en', 'sw']:
        session['lang'] = lang
    return redirect(request.referrer or url_for('home'))

@app.route('/toggle-theme')
def toggle_theme():
    session['theme'] = 'dark' if session.get('theme', 'light') == 'light' else 'light'
    return redirect(request.referrer or url_for('home'))

@app.route('/')
def home():
    all_opps = [o for o in Opportunity.get_all() if not is_deadline_passed(o.get('deadline', ''))]
    # Randomly select 3 opportunities for featured section
    featured_count = min(3, len(all_opps))
    opportunities = random.sample(all_opps, featured_count) if all_opps else []
    projects = Project.get_all()[:3]
    courses = Course.get_all()[:3]
    blog_posts = BlogPost.get_all()[:3]
    content = SiteContent.get_all()
    return render_template('home.html', opportunities=opportunities, projects=projects, 
                         courses=courses, posts=blog_posts, content=content)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/portfolio')
def portfolio():
    projects = Project.get_all()
    
    # Extract all unique technologies for filters and add tech_stack to each project
    all_technologies = set()
    for project in projects:
        tech_stack = []
        if project.get('technologies'):
            for tech in project['technologies'].split(','):
                tech = tech.strip()
                if tech:
                    all_technologies.add(tech)
                    tech_stack.append(tech)
        project['tech_stack'] = tech_stack
    all_technologies = sorted(list(all_technologies))
    
    return render_template('portfolio.html', projects=projects, all_technologies=all_technologies)

@app.route('/project/<int:id>')
def project_detail(id):
    project = Project.get_by_id(id)
    if not project:
        return render_template('404.html'), 404
    return render_template('project.html', project=project)

@app.route('/opportunities')
def opportunities():
    category = request.args.get('category', '')
    region = request.args.get('region', '')
    all_opportunities = Opportunity.get_all()
    
    opps = [o for o in all_opportunities if not is_deadline_passed(o.get('deadline', ''))]
    
    if category:
        opps = [o for o in opps if o['category'] == category]
    if region:
        opps = [o for o in opps if o['region'] == region]
    
    return render_template('opportunities.html', opportunities=opps, 
                         current_category=category, current_region=region)

@app.route('/learn')
def learn():
    courses = Course.get_all()
    return render_template('learn.html', courses=courses)

@app.route('/learn/<int:id>')
def course_detail(id):
    course = Course.get_by_id(id)
    if not course:
        return render_template('404.html'), 404
    return render_template('course.html', course=course)

def get_course_topics_data():
    """Get course topics from database, fallback to hardcoded COURSE_TOPICS if empty"""
    db_data = CourseCategory.get_with_subcategories()
    if db_data:
        return db_data
    return COURSE_TOPICS

# URL aliases (for backward compatibility with French URLs)
CATEGORY_ALIASES = {
    'mathematiques': 'math',
    'programmation': 'programming',
    'sciences': 'science'
}

def resolve_category_alias(category):
    """Convert old French URLs to new English keys"""
    return CATEGORY_ALIASES.get(category, category)


@app.route('/learn/<category>')
def learn_category(category):
    """Display subcategories for a main category (math or programming)"""
    category = resolve_category_alias(category)
    course_topics = get_course_topics_data()
    
    if category not in course_topics:
        return render_template('404.html'), 404
    
    category_data = course_topics[category]
    return render_template('learn_category.html', 
                          category=category, 
                          category_data=category_data)

@app.route('/learn/<category>/<subcategory>')
def learn_subcategory(category, subcategory):
    """Display topics list for a subcategory (e.g., algebra1, python)"""
    category = resolve_category_alias(category)
    course_topics = get_course_topics_data()
    
    if category not in course_topics:
        return render_template('404.html'), 404
    
    category_data = course_topics[category]
    if subcategory not in category_data['subcategories']:
        return render_template('404.html'), 404
    
    subcategory_data = category_data['subcategories'][subcategory]
    return render_template('learn_subcategory.html',
                          category=category,
                          category_data=category_data,
                          subcategory=subcategory,
                          subcategory_data=subcategory_data)

@app.route('/learn/<category>/<subcategory>/<topic_slug>')
def learn_topic(category, subcategory, topic_slug):
    """Display a specific topic page"""
    category = resolve_category_alias(category)
    course_topics = get_course_topics_data()
    
    if category not in course_topics:
        return render_template('404.html'), 404
    
    category_data = course_topics[category]
    if subcategory not in category_data['subcategories']:
        return render_template('404.html'), 404
    
    subcategory_data = category_data['subcategories'][subcategory]
    
    # Find the topic
    topic = None
    topic_index = 0
    for i, t in enumerate(subcategory_data['topics']):
        if t['slug'] == topic_slug:
            topic = t
            topic_index = i
            break
    
    if not topic:
        return render_template('404.html'), 404
    
    # Get previous and next topics for navigation
    topics = subcategory_data['topics']
    prev_topic = topics[topic_index - 1] if topic_index > 0 else None
    next_topic = topics[topic_index + 1] if topic_index < len(topics) - 1 else None
    
    return render_template('learn_topic.html',
                          category=category,
                          category_data=category_data,
                          subcategory=subcategory,
                          subcategory_data=subcategory_data,
                          topic=topic,
                          topic_index=topic_index,
                          prev_topic=prev_topic,
                          next_topic=next_topic)

@app.route('/blog')
def blog():
    posts = BlogPost.get_all()
    return render_template('blog.html', posts=posts)

@app.route('/blog/<slug>')
def blog_post(slug):
    post = BlogPost.get_by_slug(slug)
    if not post:
        return render_template('404.html'), 404
    return render_template('blog_post.html', post=post)

@app.route('/developers')
def developers():
    devs = Developer.get_all(approved_only=True)
    
    # Extract all unique skills for filters
    all_skills = set()
    for dev in devs:
        if dev.get('skills'):
            for skill in dev['skills'].split(','):
                skill = skill.strip()
                if skill:
                    all_skills.add(skill)
    all_skills = sorted(list(all_skills))
    
    # Count featured developers
    featured_count = sum(1 for d in devs if d.get('featured'))
    
    return render_template('developers.html', developers=devs, 
                         all_skills=all_skills, featured_count=featured_count)

@app.route('/developers/submit', methods=['POST'])
def developers_submit():
    if not validate_csrf():
        return redirect(url_for('developers'))
    
    avatar_url = ''
    if 'avatar_file' in request.files:
        uploaded_url = save_uploaded_image(request.files['avatar_file'])
        if uploaded_url:
            avatar_url = uploaded_url
    
    data = {
        'name': sanitize_input(request.form.get('name', '')),
        'skills': sanitize_input(request.form.get('skills', '')),
        'bio': sanitize_input(request.form.get('bio', '')),
        'github_url': request.form.get('github_url', ''),
        'linkedin_url': request.form.get('linkedin_url', ''),
        'website_url': request.form.get('website_url', ''),
        'avatar_url': avatar_url,
        'developer_type': request.form.get('developer_type', 'junior'),
        'location': sanitize_input(request.form.get('location', 'Kivu')),
        'status': 'submitted'
    }
    Developer.create(data)
    flash('Merci ! Votre profil a été envoyé à l\'administration pour validation.', 'success')
    return redirect(url_for('developers'))

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        flash('Utilisez le panneau admin pour vous connecter.', 'info')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('home'))

@app.route('/feedback', methods=['POST'])
def feedback():
    try:
        data = request.get_json()
        rating = int(data.get('rating', 0))
        comment = sanitize_input(data.get('comment', ''))
        page = data.get('page', '/')
        
        if 1 <= rating <= 5:
            Feedback.create(rating, comment, page)
            return jsonify({'success': True})
        return jsonify({'success': False, 'error': 'Invalid rating'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_logged_in' in session:
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return render_template('admin/login.html')
        
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        
        user = AdminUser.verify(username, password)
        if user:
            session['admin_logged_in'] = True
            session['admin_user'] = username
            session.pop('csrf_token', None)
            flash('Connexion réussie !', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Identifiants incorrects.', 'error')
    
    return render_template('admin/login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_user', None)
    flash('Déconnexion réussie.', 'success')
    return redirect(url_for('admin_login'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    stats = {
        'opportunities': len(Opportunity.get_all()),
        'projects': len(Project.get_all()),
        'courses': len(Course.get_all()),
        'blog_posts': len(BlogPost.get_all())
    }
    recent_feedback = Feedback.get_all()[:5]
    return render_template('admin/dashboard.html', stats=stats, recent_feedback=recent_feedback)

@app.route('/admin/opportunities')
@admin_required
def admin_opportunities():
    opportunities = Opportunity.get_all(published_only=False)
    return render_template('admin/opportunities.html', opportunities=opportunities)

@app.route('/admin/opportunities/new', methods=['GET', 'POST'])
@admin_required
def admin_opportunity_new():
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_opportunities'))
        
        image_url = request.form.get('image_url', '')
        if 'image_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['image_file'])
            if uploaded_url:
                image_url = uploaded_url
        
        data = {
            'title': sanitize_input(request.form.get('title', '')),
            'description': sanitize_input(request.form.get('description', '')),
            'category': request.form.get('category', 'scholarship'),
            'deadline': request.form.get('deadline', 'Rolling'),
            'location': sanitize_input(request.form.get('location', '')),
            'region': request.form.get('region', 'global'),
            'apply_url': request.form.get('apply_url', ''),
            'image_url': image_url,
            'featured': 1 if request.form.get('featured') else 0,
            'verified': 1 if request.form.get('verified') else 0,
            'published': 1 if request.form.get('published') else 0,
        }
        Opportunity.create(data)
        flash('Opportunité créée avec succès !', 'success')
        return redirect(url_for('admin_opportunities'))
    return render_template('admin/opportunity_form.html', opportunity=None)

@app.route('/admin/opportunities/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_opportunity_edit(id):
    opportunity = Opportunity.get_by_id(id)
    if not opportunity:
        flash('Opportunité non trouvée.', 'error')
        return redirect(url_for('admin_opportunities'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_opportunities'))
        
        image_url = request.form.get('image_url', '') or opportunity.get('image_url', '')
        if 'image_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['image_file'])
            if uploaded_url:
                image_url = uploaded_url
        
        data = {
            'title': sanitize_input(request.form.get('title', '')),
            'description': sanitize_input(request.form.get('description', '')),
            'category': request.form.get('category', 'scholarship'),
            'deadline': request.form.get('deadline', 'Rolling'),
            'location': sanitize_input(request.form.get('location', '')),
            'region': request.form.get('region', 'global'),
            'apply_url': request.form.get('apply_url', ''),
            'image_url': image_url,
            'featured': 1 if request.form.get('featured') else 0,
            'verified': 1 if request.form.get('verified') else 0,
            'published': 1 if request.form.get('published') else 0,
        }
        Opportunity.update(id, data)
        flash('Opportunité mise à jour !', 'success')
        return redirect(url_for('admin_opportunities'))
    return render_template('admin/opportunity_form.html', opportunity=opportunity)

@app.route('/admin/opportunities/<int:id>/publish', methods=['POST'])
@admin_required
def admin_opportunity_publish(id):
    if not validate_csrf():
        return redirect(url_for('admin_opportunities'))
    Opportunity.publish(id)
    flash('Opportunité publiée !', 'success')
    return redirect(url_for('admin_opportunities'))

@app.route('/admin/opportunities/<int:id>/unpublish', methods=['POST'])
@admin_required
def admin_opportunity_unpublish(id):
    if not validate_csrf():
        return redirect(url_for('admin_opportunities'))
    Opportunity.unpublish(id)
    flash('Opportunité dépubliée.', 'success')
    return redirect(url_for('admin_opportunities'))

@app.route('/admin/opportunities/<int:id>/delete', methods=['POST'])
@admin_required
def admin_opportunity_delete(id):
    if not validate_csrf():
        return redirect(url_for('admin_opportunities'))
    Opportunity.delete(id)
    flash('Opportunité supprimée.', 'success')
    return redirect(url_for('admin_opportunities'))

@app.route('/admin/projects')
@admin_required
def admin_projects():
    projects = Project.get_all(published_only=False)
    return render_template('admin/projects.html', projects=projects)

@app.route('/admin/projects/new', methods=['GET', 'POST'])
@admin_required
def admin_project_new():
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_projects'))
        
        image_url = request.form.get('image_url', '')
        if 'image_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['image_file'])
            if uploaded_url:
                image_url = uploaded_url
        
        data = {
            'title': sanitize_input(request.form.get('title', '')),
            'description': sanitize_input(request.form.get('description', '')),
            'problem': sanitize_input(request.form.get('problem', '')),
            'solution': sanitize_input(request.form.get('solution', '')),
            'technologies': sanitize_input(request.form.get('technologies', '')),
            'impact': sanitize_input(request.form.get('impact', '')),
            'image_url': image_url,
            'demo_url': request.form.get('demo_url', ''),
            'github_url': request.form.get('github_url', ''),
            'featured': 1 if request.form.get('featured') else 0,
            'published': 1 if request.form.get('published') else 0,
        }
        Project.create(data)
        flash('Projet créé avec succès !', 'success')
        return redirect(url_for('admin_projects'))
    return render_template('admin/project_form.html', project=None)

@app.route('/admin/projects/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_project_edit(id):
    project = Project.get_by_id(id)
    if not project:
        flash('Projet non trouvé.', 'error')
        return redirect(url_for('admin_projects'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_projects'))
        
        image_url = request.form.get('image_url', '') or project.get('image_url', '')
        if 'image_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['image_file'])
            if uploaded_url:
                image_url = uploaded_url
        
        data = {
            'title': sanitize_input(request.form.get('title', '')),
            'description': sanitize_input(request.form.get('description', '')),
            'problem': sanitize_input(request.form.get('problem', '')),
            'solution': sanitize_input(request.form.get('solution', '')),
            'technologies': sanitize_input(request.form.get('technologies', '')),
            'impact': sanitize_input(request.form.get('impact', '')),
            'image_url': image_url,
            'demo_url': request.form.get('demo_url', ''),
            'github_url': request.form.get('github_url', ''),
            'featured': 1 if request.form.get('featured') else 0,
            'published': 1 if request.form.get('published') else 0,
        }
        Project.update(id, data)
        flash('Projet mis à jour !', 'success')
        return redirect(url_for('admin_projects'))
    return render_template('admin/project_form.html', project=project)

@app.route('/admin/projects/<int:id>/delete', methods=['POST'])
@admin_required
def admin_project_delete(id):
    if not validate_csrf():
        return redirect(url_for('admin_projects'))
    Project.delete(id)
    flash('Projet supprimé.', 'success')
    return redirect(url_for('admin_projects'))

@app.route('/admin/courses/new', methods=['GET', 'POST'])
@admin_required
def admin_course_new():
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_courses_list'))
        
        image_url = request.form.get('image_url', '')
        if 'image_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['image_file'])
            if uploaded_url:
                image_url = uploaded_url
        
        data = {
            'title': sanitize_input(request.form.get('title', '')),
            'description': sanitize_input(request.form.get('description', '')),
            'category': request.form.get('category', 'programming'),
            'instructor': sanitize_input(request.form.get('instructor', 'Kivu Tech')),
            'duration': request.form.get('duration', ''),
            'level': request.form.get('level', 'débutant'),
            'image_url': image_url,
            'published': 1 if request.form.get('published') else 0,
        }
        course_id = Course.create(data)
        flash('Cours créé avec succès !', 'success')
        return redirect(url_for('admin_course_lessons', id=course_id))
    return render_template('admin/course_form.html', course=None)

@app.route('/admin/courses/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_course_edit(id):
    course = Course.get_by_id(id)
    if not course:
        flash('Cours non trouvé.', 'error')
        return redirect(url_for('admin_courses_list'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_courses_list'))
        
        image_url = request.form.get('image_url', '') or course.get('image_url', '')
        if 'image_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['image_file'])
            if uploaded_url:
                image_url = uploaded_url
        
        data = {
            'title': sanitize_input(request.form.get('title', '')),
            'description': sanitize_input(request.form.get('description', '')),
            'category': request.form.get('category', 'programming'),
            'instructor': sanitize_input(request.form.get('instructor', 'Kivu Tech')),
            'duration': request.form.get('duration', ''),
            'level': request.form.get('level', 'débutant'),
            'image_url': image_url,
            'published': 1 if request.form.get('published') else 0,
        }
        Course.update(id, data)
        flash('Cours mis à jour !', 'success')
        return redirect(url_for('admin_courses_list'))
    return render_template('admin/course_form.html', course=course)

@app.route('/admin/courses/<int:id>/lessons')
@admin_required
def admin_course_lessons(id):
    course = Course.get_by_id(id)
    if not course:
        flash('Cours non trouvé.', 'error')
        return redirect(url_for('admin_courses_list'))
    return render_template('admin/lessons.html', course=course)

@app.route('/admin/courses/<int:course_id>/lessons/add', methods=['POST'])
@admin_required
def admin_lesson_add(course_id):
    if not validate_csrf():
        return redirect(url_for('admin_course_lessons', id=course_id))
    data = {
        'title': sanitize_input(request.form.get('title', '')),
        'duration': request.form.get('duration', ''),
        'video_url': request.form.get('video_url', ''),
    }
    Course.add_lesson(course_id, data)
    flash('Leçon ajoutée !', 'success')
    return redirect(url_for('admin_course_lessons', id=course_id))

@app.route('/admin/lessons/<int:lesson_id>/delete', methods=['POST'])
@admin_required
def admin_lesson_delete(lesson_id):
    if not validate_csrf():
        return redirect(url_for('admin_courses_list'))
    db = get_db()
    lesson = db.execute('SELECT course_id FROM lessons WHERE id = ?', (lesson_id,)).fetchone()
    db.close()
    course_id = lesson['course_id'] if lesson else None
    Course.delete_lesson(lesson_id)
    flash('Leçon supprimée.', 'success')
    if course_id:
        return redirect(url_for('admin_course_lessons', id=course_id))
    return redirect(url_for('admin_courses_list'))

@app.route('/admin/courses/<int:id>/delete', methods=['POST'])
@admin_required
def admin_course_delete(id):
    if not validate_csrf():
        return redirect(url_for('admin_courses_list'))
    Course.delete(id)
    flash('Cours supprimé.', 'success')
    return redirect(url_for('admin_courses_list'))

@app.route('/admin/blog')
@admin_required
def admin_blog():
    posts = BlogPost.get_all(published_only=False)
    return render_template('admin/blog.html', posts=posts)

@app.route('/admin/blog/new', methods=['GET', 'POST'])
@admin_required
def admin_post_new():
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_blog'))
        
        image_url = request.form.get('image_url', '')
        if 'image_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['image_file'])
            if uploaded_url:
                image_url = uploaded_url
        
        data = {
            'title': sanitize_input(request.form.get('title', '')),
            'slug': request.form.get('slug', '').lower().replace(' ', '-'),
            'excerpt': sanitize_input(request.form.get('excerpt', '')),
            'content': sanitize_input(request.form.get('content', '')),
            'category': request.form.get('category', 'technology'),
            'image_url': image_url,
            'read_time': int(request.form.get('read_time', 5)),
            'featured': 1 if request.form.get('featured') else 0,
            'published': 1 if request.form.get('published') else 0,
        }
        BlogPost.create(data)
        flash('Article créé avec succès !', 'success')
        return redirect(url_for('admin_blog'))
    return render_template('admin/post_form.html', post=None)

@app.route('/admin/blog/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_post_edit(id):
    post = BlogPost.get_by_id(id)
    if not post:
        flash('Article non trouvé.', 'error')
        return redirect(url_for('admin_blog'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_blog'))
        
        image_url = request.form.get('image_url', '') or post.get('image_url', '')
        if 'image_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['image_file'])
            if uploaded_url:
                image_url = uploaded_url
        
        data = {
            'title': sanitize_input(request.form.get('title', '')),
            'slug': request.form.get('slug', '').lower().replace(' ', '-'),
            'excerpt': sanitize_input(request.form.get('excerpt', '')),
            'content': sanitize_input(request.form.get('content', '')),
            'category': request.form.get('category', 'technology'),
            'image_url': image_url,
            'read_time': int(request.form.get('read_time', 5)),
            'featured': 1 if request.form.get('featured') else 0,
            'published': 1 if request.form.get('published') else 0,
        }
        BlogPost.update(id, data)
        flash('Article mis à jour !', 'success')
        return redirect(url_for('admin_blog'))
    return render_template('admin/post_form.html', post=post)

@app.route('/admin/blog/<int:id>/delete', methods=['POST'])
@admin_required
def admin_post_delete(id):
    if not validate_csrf():
        return redirect(url_for('admin_blog'))
    BlogPost.delete(id)
    flash('Article supprimé.', 'success')
    return redirect(url_for('admin_blog'))

@app.route('/admin/content', methods=['GET', 'POST'])
@admin_required
def admin_content():
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_content'))
        fields = ['hero_title_fr', 'hero_subtitle_fr', 'hero_title_en', 'hero_subtitle_en',
                  'hero_title_sw', 'hero_subtitle_sw', 'metric_youth', 'metric_workshops',
                  'metric_projects', 'admin_email']
        for field in fields:
            value = sanitize_input(request.form.get(field, ''))
            SiteContent.set(field, value)
        flash('Contenu mis à jour !', 'success')
        return redirect(url_for('admin_content'))
    
    content = SiteContent.get_all()
    return render_template('admin/content.html', content=content)

@app.route('/admin/feedback')
@admin_required
def admin_feedback():
    feedback = Feedback.get_all()
    return render_template('admin/feedback.html', feedback=feedback)

@app.route('/admin/developers')
@admin_required
def admin_developers():
    status_filter = request.args.get('status', 'all')
    if status_filter == 'all':
        devs = Developer.get_all(approved_only=False)
    elif status_filter == 'submitted':
        devs = Developer.get_pending()
    else:
        all_devs = Developer.get_all(approved_only=False)
        devs = [d for d in all_devs if d.get('status') == status_filter]
    
    pending_count = len(Developer.get_pending())
    return render_template('admin/developers.html', developers=devs, 
                         status_filter=status_filter, pending_count=pending_count)

@app.route('/admin/developers/new', methods=['GET', 'POST'])
@admin_required
def admin_developer_new():
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_developers'))
        
        avatar_url = request.form.get('avatar_url', '')
        if 'avatar_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['avatar_file'])
            if uploaded_url:
                avatar_url = uploaded_url
        
        data = {
            'name': sanitize_input(request.form.get('name', '')),
            'skills': sanitize_input(request.form.get('skills', '')),
            'bio': sanitize_input(request.form.get('bio', '')),
            'github_url': request.form.get('github_url', ''),
            'linkedin_url': request.form.get('linkedin_url', ''),
            'website_url': request.form.get('website_url', ''),
            'avatar_url': avatar_url,
            'developer_type': request.form.get('developer_type', 'junior'),
            'location': sanitize_input(request.form.get('location', 'Kivu')),
            'featured': 1 if request.form.get('featured') else 0,
            'status': 'approved'
        }
        Developer.create(data)
        flash('Développeur ajouté avec succès !', 'success')
        return redirect(url_for('admin_developers'))
    return render_template('admin/developer_form.html', developer=None)

@app.route('/admin/developers/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_developer_edit(id):
    developer = Developer.get_by_id(id)
    if not developer:
        flash('Développeur non trouvé.', 'error')
        return redirect(url_for('admin_developers'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_developers'))
        
        avatar_url = request.form.get('avatar_url', '') or developer.get('avatar_url', '')
        if 'avatar_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['avatar_file'])
            if uploaded_url:
                avatar_url = uploaded_url
        
        data = {
            'name': sanitize_input(request.form.get('name', '')),
            'skills': sanitize_input(request.form.get('skills', '')),
            'bio': sanitize_input(request.form.get('bio', '')),
            'github_url': request.form.get('github_url', ''),
            'linkedin_url': request.form.get('linkedin_url', ''),
            'website_url': request.form.get('website_url', ''),
            'avatar_url': avatar_url,
            'developer_type': request.form.get('developer_type', 'junior'),
            'location': sanitize_input(request.form.get('location', 'Kivu')),
            'featured': 1 if request.form.get('featured') else 0,
        }
        Developer.update(id, data)
        flash('Développeur mis à jour !', 'success')
        return redirect(url_for('admin_developers'))
    return render_template('admin/developer_form.html', developer=developer)

@app.route('/admin/developers/<int:id>/delete', methods=['POST'])
@admin_required
def admin_developer_delete(id):
    Developer.delete(id)
    flash('Développeur supprimé.', 'success')
    return redirect(url_for('admin_developers'))

@app.route('/admin/developers/<int:id>/approve', methods=['POST'])
@admin_required
def admin_developer_approve(id):
    Developer.approve(id)
    flash('Développeur approuvé et visible publiquement.', 'success')
    return redirect(url_for('admin_developers'))

@app.route('/admin/developers/<int:id>/reject', methods=['POST'])
@admin_required
def admin_developer_reject(id):
    Developer.reject(id)
    flash('Développeur rejeté.', 'success')
    return redirect(url_for('admin_developers'))


@app.route('/register', methods=['GET', 'POST'])
def user_register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return render_template('register.html')
        
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        name = sanitize_input(request.form.get('name', ''))
        
        if not email or not password or not name:
            flash('Tous les champs sont requis.', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Les mots de passe ne correspondent pas.', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Le mot de passe doit contenir au moins 6 caractères.', 'error')
            return render_template('register.html')
        
        user_id = User.create(email, password, name)
        if user_id:
            user = User.get_by_id(user_id)
            login_user(user)
            flash('Compte créé avec succès !', 'success')
            return redirect(url_for('home'))
        else:
            flash('Cet email est déjà utilisé.', 'error')
    
    return render_template('register.html')


@app.route('/user/login', methods=['GET', 'POST'])
def user_login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return render_template('user_login.html')
        
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        
        user = User.verify(email, password)
        if user:
            login_user(user)
            flash('Connexion réussie !', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('home'))
        else:
            flash('Email ou mot de passe incorrect.', 'error')
    
    return render_template('user_login.html')


@app.route('/user/logout')
@login_required
def user_logout():
    logout_user()
    flash('Déconnexion réussie.', 'success')
    return redirect(url_for('home'))


@app.route('/profile')
@login_required
def user_profile():
    developer = Developer.get_by_user_id(current_user.id)
    favorites = Favorite.get_user_favorites(current_user.id)
    
    favorite_opportunities = []
    favorite_projects = []
    
    for fav in favorites:
        if fav['item_type'] == 'opportunity':
            opp = Opportunity.get_by_id(fav['item_id'])
            if opp:
                favorite_opportunities.append(opp)
        elif fav['item_type'] == 'project':
            proj = Project.get_by_id(fav['item_id'])
            if proj:
                favorite_projects.append(proj)
    
    return render_template('profile.html', developer=developer, 
                         favorite_opportunities=favorite_opportunities,
                         favorite_projects=favorite_projects)


@app.route('/developers/edit', methods=['GET', 'POST'])
@login_required
def developer_edit():
    developer = Developer.get_by_user_id(current_user.id)
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('developer_edit'))
        
        avatar_url = ''
        if developer:
            avatar_url = developer.get('avatar_url', '')
        
        if 'avatar_file' in request.files:
            uploaded_url = save_uploaded_image(request.files['avatar_file'])
            if uploaded_url:
                avatar_url = uploaded_url
        
        data = {
            'name': sanitize_input(request.form.get('name', '')),
            'skills': sanitize_input(request.form.get('skills', '')),
            'bio': sanitize_input(request.form.get('bio', '')),
            'github_url': request.form.get('github_url', ''),
            'linkedin_url': request.form.get('linkedin_url', ''),
            'website_url': request.form.get('website_url', ''),
            'avatar_url': avatar_url,
            'developer_type': request.form.get('developer_type', 'junior'),
            'location': sanitize_input(request.form.get('location', 'Kivu')),
        }
        
        if developer:
            Developer.update(developer['id'], data)
            flash('Profil mis à jour !', 'success')
        else:
            data['status'] = 'submitted'
            data['user_id'] = current_user.id
            dev_id = Developer.create(data)
            Developer.link_to_user(dev_id, current_user.id)
            User.update(current_user.id, {'name': current_user.name, 'avatar_url': avatar_url, 'is_developer': 1})
            flash('Profil créé ! En attente de validation par l\'admin.', 'success')
        
        return redirect(url_for('user_profile'))
    
    return render_template('developer_edit.html', developer=developer)


@app.route('/favorites/toggle', methods=['POST'])
@login_required
def toggle_favorite():
    data = request.get_json()
    
    csrf_token = data.get('csrf_token') or request.headers.get('X-CSRFToken')
    if not csrf_token or csrf_token != session.get('csrf_token'):
        return jsonify({'success': False, 'error': 'Invalid CSRF token'}), 403
    
    item_type = data.get('item_type')
    item_id = data.get('item_id')
    
    if item_type not in ['opportunity', 'project']:
        return jsonify({'success': False, 'error': 'Invalid item type'}), 400
    
    is_favorited = Favorite.toggle(current_user.id, item_type, item_id)
    return jsonify({'success': True, 'is_favorited': is_favorited})


@app.route('/favorites')
@login_required
def favorites():
    user_favorites = Favorite.get_user_favorites(current_user.id)
    
    opportunities = []
    projects = []
    
    for fav in user_favorites:
        if fav['item_type'] == 'opportunity':
            opp = Opportunity.get_by_id(fav['item_id'])
            if opp:
                opportunities.append(opp)
        elif fav['item_type'] == 'project':
            proj = Project.get_by_id(fav['item_id'])
            if proj:
                projects.append(proj)
    
    return render_template('favorites.html', opportunities=opportunities, projects=projects)


@app.route('/forum')
def forum():
    threads = Thread.get_all()
    return render_template('forum.html', threads=threads)


@app.route('/forum/new', methods=['GET', 'POST'])
@login_required
def forum_new_thread():
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('forum'))
        
        title = sanitize_input(request.form.get('title', ''))
        category = request.form.get('category', 'general')
        content = sanitize_input(request.form.get('content', ''))
        
        if not title or not content:
            flash('Le titre et le contenu sont requis.', 'error')
            return render_template('forum_new.html')
        
        thread_id = Thread.create(title, current_user.id, category, content)
        flash('Discussion créée !', 'success')
        return redirect(url_for('forum_thread', id=thread_id))
    
    return render_template('forum_new.html')


@app.route('/forum/<int:id>', methods=['GET', 'POST'])
def forum_thread(id):
    thread = Thread.get_by_id(id)
    if not thread:
        return render_template('404.html'), 404
    
    if request.method == 'POST':
        if not current_user.is_authenticated:
            flash('Connectez-vous pour répondre.', 'info')
            return redirect(url_for('user_login', next=request.url))
        
        if not validate_csrf():
            return redirect(url_for('forum_thread', id=id))
        
        content = sanitize_input(request.form.get('content', ''))
        if content:
            Message.create(id, current_user.id, content)
            flash('Message envoyé !', 'success')
        return redirect(url_for('forum_thread', id=id))
    
    messages = Message.get_by_thread(id)
    return render_template('forum_thread.html', thread=thread, messages=messages)


@app.route('/messages')
@login_required
def messages_inbox():
    conversations = DirectMessage.get_conversations(current_user.id)
    return render_template('messages.html', conversations=conversations)


@app.route('/messages/<int:user_id>', methods=['GET', 'POST'])
@login_required
def messages_conversation(user_id):
    other_user = User.get_by_id(user_id)
    if not other_user:
        return render_template('404.html'), 404
    
    DirectMessage.mark_as_read(user_id, current_user.id)
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('messages_conversation', user_id=user_id))
        
        content = sanitize_input(request.form.get('content', ''))
        if content:
            DirectMessage.send(current_user.id, user_id, content)
        return redirect(url_for('messages_conversation', user_id=user_id))
    
    conversation = DirectMessage.get_conversation(current_user.id, user_id)
    return render_template('messages_conversation.html', other_user=other_user, conversation=conversation)


@app.route('/messages/new/<int:user_id>', methods=['GET', 'POST'])
@login_required
def messages_new(user_id):
    other_user = User.get_by_id(user_id)
    if not other_user:
        return render_template('404.html'), 404
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('messages_new', user_id=user_id))
        
        content = sanitize_input(request.form.get('content', ''))
        if content:
            DirectMessage.send(current_user.id, user_id, content)
            flash('Message envoyé !', 'success')
            return redirect(url_for('messages_conversation', user_id=user_id))
    
    return render_template('messages_new.html', other_user=other_user)


@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.get_all()
    return render_template('admin/users.html', users=users)


@app.route('/admin/threads')
@admin_required
def admin_threads():
    threads = Thread.get_all()
    return render_template('admin/threads.html', threads=threads)


@app.route('/admin/threads/<int:id>/delete', methods=['POST'])
@admin_required
def admin_thread_delete(id):
    Thread.delete(id)
    flash('Discussion supprimée.', 'success')
    return redirect(url_for('admin_threads'))


# Course Topics Admin Routes (Three-Level Navigation)
@app.route('/admin/courses')
@admin_required
def admin_courses_list():
    """Manage courses (subcategories) with domain filtering"""
    domains = CourseCategory.get_all()
    all_courses = CourseSubcategory.get_all()
    all_topics = CourseTopic.get_all()
    
    selected_domain = request.args.get('domain', '')
    selected_domain_name = ''
    
    # Filter courses by domain
    if selected_domain:
        courses = [c for c in all_courses if c.get('category_key') == selected_domain]
        domain_obj = next((d for d in domains if d['key'] == selected_domain), None)
        selected_domain_name = domain_obj['name'] if domain_obj else ''
    else:
        courses = all_courses
    
    # Count topics per course
    topic_counts = {}
    for course in all_courses:
        topic_counts[course['key']] = len([t for t in all_topics if t.get('subcategory_key') == course['key']])
    
    # Count courses per domain
    domain_course_counts = {}
    for domain in domains:
        domain_course_counts[domain['key']] = len([c for c in all_courses if c.get('category_key') == domain['key']])
    
    return render_template('admin/courses.html',
                          domains=domains,
                          courses=courses,
                          selected_domain=selected_domain,
                          selected_domain_name=selected_domain_name,
                          topic_counts=topic_counts,
                          domain_course_counts=domain_course_counts)


@app.route('/admin/course-topics')
@admin_required
def admin_course_topics_list():
    """Manage topics with domain -> course cascading filter"""
    import json
    
    domains = CourseCategory.get_all()
    all_courses = CourseSubcategory.get_all()
    all_topics = CourseTopic.get_all()
    
    selected_domain = request.args.get('domain', '')
    selected_course = request.args.get('course', '')
    selected_domain_name = ''
    selected_course_name = ''
    
    # Filter courses by domain for dropdown
    if selected_domain:
        filtered_courses = [c for c in all_courses if c.get('category_key') == selected_domain]
        domain_obj = next((d for d in domains if d['key'] == selected_domain), None)
        selected_domain_name = domain_obj['name'] if domain_obj else ''
    else:
        filtered_courses = []
    
    # Filter topics by course
    topics = []
    if selected_course:
        topics = [t for t in all_topics if t.get('subcategory_key') == selected_course]
        course_obj = next((c for c in all_courses if c['key'] == selected_course), None)
        selected_course_name = course_obj['name'] if course_obj else ''
    
    # Build JSON for dynamic dropdown
    all_courses_dict = {}
    for domain in domains:
        all_courses_dict[domain['key']] = [
            {'key': c['key'], 'name': c['name'], 'id': c['id']}
            for c in all_courses if c.get('category_key') == domain['key']
        ]
    
    return render_template('admin/course_topics.html',
                          domains=domains,
                          filtered_courses=filtered_courses,
                          topics=topics,
                          selected_domain=selected_domain,
                          selected_course=selected_course,
                          selected_domain_name=selected_domain_name,
                          selected_course_name=selected_course_name,
                          all_courses_json=json.dumps(all_courses_dict))


# Legacy redirect
@app.route('/admin/course-topics-old')
@admin_required
def admin_course_topics():
    return redirect(url_for('admin_course_topics_list'))


@app.route('/admin/course-topics/categories/new', methods=['GET', 'POST'])
@admin_required
def admin_course_category_new():
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_course_category_new'))
        
        data = {
            'key': sanitize_input(request.form.get('key', '')),
            'name': sanitize_input(request.form.get('name', '')),
            'order_num': int(request.form.get('order_num', 0))
        }
        CourseCategory.create(data)
        flash('Domaine créé avec succès.', 'success')
        return redirect(url_for('admin_courses_list'))
    
    return render_template('admin/course_category_form.html', category=None)


@app.route('/admin/course-topics/categories/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_course_category_edit(id):
    category = CourseCategory.get_by_id(id)
    if not category:
        flash('Domaine non trouvé.', 'error')
        return redirect(url_for('admin_courses_list'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_course_category_edit', id=id))
        
        data = {
            'key': sanitize_input(request.form.get('key', '')),
            'name': sanitize_input(request.form.get('name', '')),
            'order_num': int(request.form.get('order_num', 0))
        }
        CourseCategory.update(id, data)
        flash('Domaine mis à jour.', 'success')
        return redirect(url_for('admin_courses_list'))
    
    return render_template('admin/course_category_form.html', category=category)


@app.route('/admin/course-topics/categories/<int:id>/delete', methods=['POST'])
@admin_required
def admin_course_category_delete(id):
    CourseCategory.delete(id)
    flash('Domaine supprimé.', 'success')
    return redirect(url_for('admin_courses_list'))


@app.route('/admin/course-topics/subcategories/new', methods=['GET', 'POST'])
@admin_required
def admin_course_subcategory_new():
    categories = CourseCategory.get_all()
    preselected_domain = request.args.get('domain', '')
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_course_subcategory_new'))
        
        data = {
            'category_id': int(request.form.get('category_id', 0)),
            'key': sanitize_input(request.form.get('key', '')),
            'name': sanitize_input(request.form.get('name', '')),
            'description': sanitize_input(request.form.get('description', '')),
            'order_num': int(request.form.get('order_num', 0))
        }
        CourseSubcategory.create(data)
        flash('Cours créé avec succès.', 'success')
        return redirect(url_for('admin_courses_list'))
    
    return render_template('admin/course_subcategory_form.html', subcategory=None, categories=categories, preselected_domain=preselected_domain)


@app.route('/admin/course-topics/subcategories/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_course_subcategory_edit(id):
    subcategory = CourseSubcategory.get_by_id(id)
    categories = CourseCategory.get_all()
    
    if not subcategory:
        flash('Cours non trouvé.', 'error')
        return redirect(url_for('admin_courses_list'))
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_course_subcategory_edit', id=id))
        
        data = {
            'category_id': int(request.form.get('category_id', 0)),
            'key': sanitize_input(request.form.get('key', '')),
            'name': sanitize_input(request.form.get('name', '')),
            'description': sanitize_input(request.form.get('description', '')),
            'order_num': int(request.form.get('order_num', 0))
        }
        CourseSubcategory.update(id, data)
        flash('Cours mis à jour.', 'success')
        return redirect(url_for('admin_courses_list'))
    
    return render_template('admin/course_subcategory_form.html', subcategory=subcategory, categories=categories, preselected_domain='')


@app.route('/admin/course-topics/subcategories/<int:id>/delete', methods=['POST'])
@admin_required
def admin_course_subcategory_delete(id):
    CourseSubcategory.delete(id)
    flash('Cours supprimé.', 'success')
    return redirect(url_for('admin_courses_list'))


@app.route('/admin/course-topics/topics/new', methods=['GET', 'POST'])
@admin_required
def admin_course_topic_new():
    import json
    
    domains = CourseCategory.get_all()
    subcategories = CourseSubcategory.get_all()
    
    preselected_domain = request.args.get('domain', '')
    preselected_course = request.args.get('course', '')
    preselected_subcategory_id = None
    preselected_domain_name = ''
    preselected_course_name = ''
    
    # Get subcategory ID and names from preselected course
    if preselected_course:
        subcat = next((s for s in subcategories if s['key'] == preselected_course), None)
        if subcat:
            preselected_subcategory_id = subcat['id']
            preselected_course_name = subcat['name']
    
    if preselected_domain:
        domain = next((d for d in domains if d['key'] == preselected_domain), None)
        if domain:
            preselected_domain_name = domain['name']
    
    # Build JSON for dynamic dropdown
    all_courses_dict = {}
    for domain in domains:
        all_courses_dict[domain['key']] = [
            {'key': c['key'], 'name': c['name'], 'id': c['id']}
            for c in subcategories if c.get('category_key') == domain['key']
        ]
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_course_topic_new'))
        
        data = {
            'subcategory_id': int(request.form.get('subcategory_id', 0)),
            'name': sanitize_input(request.form.get('name', '')),
            'slug': sanitize_input(request.form.get('slug', '')),
            'content': request.form.get('content', ''),
            'video_url': sanitize_input(request.form.get('video_url', '')),
            'order_num': int(request.form.get('order_num', 0))
        }
        CourseTopic.create(data)
        flash('Sujet créé avec succès.', 'success')
        
        # Redirect back to topics list with filters
        redirect_domain = request.form.get('redirect_domain', '')
        redirect_course = request.form.get('redirect_course', '')
        if redirect_domain and redirect_course:
            return redirect(url_for('admin_course_topics_list', domain=redirect_domain, course=redirect_course))
        return redirect(url_for('admin_course_topics_list'))
    
    return render_template('admin/course_topic_form.html', 
                          topic=None, 
                          subcategories=subcategories,
                          domains=domains,
                          preselected_domain=preselected_domain,
                          preselected_course=preselected_course,
                          preselected_subcategory_id=preselected_subcategory_id,
                          preselected_domain_name=preselected_domain_name,
                          preselected_course_name=preselected_course_name,
                          all_courses_json=json.dumps(all_courses_dict))


@app.route('/admin/course-topics/topics/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_course_topic_edit(id):
    import json
    
    topic = CourseTopic.get_by_id(id)
    domains = CourseCategory.get_all()
    subcategories = CourseSubcategory.get_all()
    
    if not topic:
        flash('Sujet non trouvé.', 'error')
        return redirect(url_for('admin_course_topics_list'))
    
    # Get preselected values from query params or from topic
    preselected_domain = request.args.get('domain', '')
    preselected_course = request.args.get('course', '')
    
    # If not in query params, derive from topic's subcategory
    if not preselected_domain or not preselected_course:
        subcat = next((s for s in subcategories if s['id'] == topic['subcategory_id']), None)
        if subcat:
            preselected_course = subcat['key']
            preselected_domain = subcat.get('category_key', '')
    
    preselected_subcategory_id = topic['subcategory_id']
    preselected_domain_name = ''
    preselected_course_name = ''
    
    if preselected_course:
        subcat = next((s for s in subcategories if s['key'] == preselected_course), None)
        if subcat:
            preselected_course_name = subcat['name']
    
    if preselected_domain:
        domain = next((d for d in domains if d['key'] == preselected_domain), None)
        if domain:
            preselected_domain_name = domain['name']
    
    # Build JSON for dynamic dropdown
    all_courses_dict = {}
    for domain in domains:
        all_courses_dict[domain['key']] = [
            {'key': c['key'], 'name': c['name'], 'id': c['id']}
            for c in subcategories if c.get('category_key') == domain['key']
        ]
    
    if request.method == 'POST':
        if not validate_csrf():
            return redirect(url_for('admin_course_topic_edit', id=id))
        
        data = {
            'subcategory_id': int(request.form.get('subcategory_id', 0)),
            'name': sanitize_input(request.form.get('name', '')),
            'slug': sanitize_input(request.form.get('slug', '')),
            'content': request.form.get('content', ''),
            'video_url': sanitize_input(request.form.get('video_url', '')),
            'order_num': int(request.form.get('order_num', 0))
        }
        CourseTopic.update(id, data)
        flash('Sujet mis à jour.', 'success')
        
        # Redirect back to topics list with filters
        redirect_domain = request.form.get('redirect_domain', '')
        redirect_course = request.form.get('redirect_course', '')
        if redirect_domain and redirect_course:
            return redirect(url_for('admin_course_topics_list', domain=redirect_domain, course=redirect_course))
        return redirect(url_for('admin_course_topics_list'))
    
    return render_template('admin/course_topic_form.html', 
                          topic=topic, 
                          subcategories=subcategories,
                          domains=domains,
                          preselected_domain=preselected_domain,
                          preselected_course=preselected_course,
                          preselected_subcategory_id=preselected_subcategory_id,
                          preselected_domain_name=preselected_domain_name,
                          preselected_course_name=preselected_course_name,
                          all_courses_json=json.dumps(all_courses_dict))


@app.route('/admin/course-topics/topics/<int:id>/delete', methods=['POST'])
@admin_required
def admin_course_topic_delete(id):
    CourseTopic.delete(id)
    flash('Sujet supprimé.', 'success')
    
    # Redirect back with filters
    redirect_domain = request.form.get('redirect_domain', '')
    redirect_course = request.form.get('redirect_course', '')
    if redirect_domain and redirect_course:
        return redirect(url_for('admin_course_topics_list', domain=redirect_domain, course=redirect_course))
    return redirect(url_for('admin_course_topics_list'))


@app.route('/admin/course-topics/seed', methods=['POST'])
@admin_required
def admin_course_topics_seed():
    """Seed the database with initial COURSE_TOPICS data"""
    if not validate_csrf():
        return redirect(url_for('admin_courses_list'))
    
    # Check if already seeded
    existing = CourseCategory.get_all()
    if existing:
        flash('Les données sont déjà présentes. Supprimez-les d\'abord si vous voulez réinitialiser.', 'warning')
        return redirect(url_for('admin_course_topics'))
    
    # Seed from COURSE_TOPICS
    order = 0
    for cat_key, cat_data in COURSE_TOPICS.items():
        cat_id = CourseCategory.create({
            'key': cat_key,
            'name': cat_data['name'],
            'order_num': order
        })
        order += 1
        
        subcat_order = 0
        for subcat_key, subcat_data in cat_data['subcategories'].items():
            subcat_id = CourseSubcategory.create({
                'category_id': cat_id,
                'key': subcat_key,
                'name': subcat_data['name'],
                'description': subcat_data.get('description', ''),
                'order_num': subcat_order
            })
            subcat_order += 1
            
            topic_order = 0
            for topic in subcat_data.get('topics', []):
                CourseTopic.create({
                    'subcategory_id': subcat_id,
                    'name': topic['name'],
                    'slug': topic['slug'],
                    'content': topic.get('content', ''),
                    'video_url': topic.get('video_url', ''),
                    'order_num': topic_order
                })
                topic_order += 1
    
    flash('Données initiales importées avec succès!', 'success')
    return redirect(url_for('admin_course_topics'))


@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
