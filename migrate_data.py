"""
Migration script to populate the database with existing data from app.py
Run this once to migrate all data to the new SQLite database.
"""
import os
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))

from models import init_db, get_db, AdminUser
from werkzeug.security import generate_password_hash

def migrate():
    print("Initializing database...")
    init_db()
    
    db = get_db()
    
    opportunities = [
        {"title": "Mastercard Foundation Scholars Program 2026", "description": "Bourses entièrement financées pour les jeunes Africains engagés à contribuer à leurs communautés.", "category": "scholarship", "deadline": "2026-03-15", "location": "Divers pays", "region": "global", "apply_url": "https://mastercardfdn.org/scholars", "image_url": "/static/images/mastercard-scholars.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "Google Summer of Code 2026", "description": "Programme de mentorat mondial pour introduire les nouveaux contributeurs au développement open source.", "category": "program", "deadline": "2026-04-04", "location": "À distance", "region": "global", "apply_url": "https://summerofcode.withgoogle.com", "image_url": "/static/images/google-summer-code.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "Mandela Washington Fellowship 2026", "description": "Programme phare de YALI pour les jeunes leaders africains.", "category": "fellowship", "deadline": "2026-09-30", "location": "États-Unis", "region": "usa", "apply_url": "https://yali.state.gov/mwf", "image_url": "/static/images/mandela-fellowship.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "Africa Tech Summit Hackathon", "description": "Hackathon de 48 heures rassemblant des développeurs de toute l'Afrique.", "category": "hackathon", "deadline": "2026-02-28", "location": "Nairobi, Kenya", "region": "africa", "apply_url": "https://example.com/hackathon", "image_url": "/static/images/africa-tech-hackathon.jpg", "featured": 1, "published": 1, "verified": 0},
        {"title": "Bourses Chevening 2026/2027", "description": "Programme de bourses du gouvernement britannique. Couvre les frais de scolarité et de vie.", "category": "scholarship", "deadline": "2026-11-07", "location": "Royaume-Uni", "region": "europe", "apply_url": "https://www.chevening.org", "image_url": "/static/images/chevening-scholarship.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "African Leadership Academy", "description": "Programme pré-universitaire de deux ans en Afrique du Sud pour les futurs leaders africains.", "category": "program", "deadline": "Rolling", "location": "Afrique du Sud", "region": "africa", "apply_url": "https://www.africanleadershipacademy.org", "image_url": "/static/images/african-leadership-academy.jpg", "featured": 0, "published": 1, "verified": 1},
        {"title": "FRIJEUNES – Emplois, Stages et Formations", "description": "Plateforme francophone regroupant des opportunités d'emploi, stages, formations et projets pour les jeunes africains.", "category": "internship", "deadline": "Rolling", "location": "Afrique francophone", "region": "africa", "apply_url": "https://frifrancejeunes.com", "image_url": "/static/images/frijeunes.jpg", "featured": 1, "published": 1, "verified": 0},
        {"title": "Stages et Bourses PNUD (UNDP)", "description": "Programme de stages auprès du Programme des Nations Unies pour le Développement. Opportunités dans plus de 170 pays.", "category": "internship", "deadline": "Rolling", "location": "International", "region": "global", "apply_url": "https://www.undp.org/careers/internships", "image_url": "/static/images/undp-stages.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "Youth Opportunities – Incubation et Mentorat", "description": "Programmes d'incubation, mentorat et développement de compétences pour les jeunes entrepreneurs africains.", "category": "program", "deadline": "Rolling", "location": "Afrique", "region": "africa", "apply_url": "https://www.youthop.com", "image_url": "/static/images/youth-opportunities.jpg", "featured": 1, "published": 1, "verified": 0},
        {"title": "Opportunity Desk Africa", "description": "Bourses entièrement financées, stages internationaux et emplois pour les jeunes du monde entier.", "category": "scholarship", "deadline": "Rolling", "location": "International", "region": "global", "apply_url": "https://opportunitydesk.org", "image_url": "/static/images/opportunity-desk.jpg", "featured": 1, "published": 1, "verified": 0},
        {"title": "Bourses et Opportunités en Ligne", "description": "Catalogue de programmes de bourses et formations en ligne gratuites pour étudiants africains.", "category": "scholarship", "deadline": "Rolling", "location": "En ligne", "region": "global", "apply_url": "https://www.scholars4dev.com", "image_url": "/static/images/bourses-en-ligne.jpg", "featured": 0, "published": 1, "verified": 0},
        {"title": "Bourses DAAD (Allemagne)", "description": "Programme de bourses du gouvernement allemand. 934€/mois + assurance santé + frais de scolarité.", "category": "scholarship", "deadline": "2026-11-27", "location": "Allemagne", "region": "europe", "apply_url": "https://www.daad.de/en/study-and-research-in-germany/scholarships/", "image_url": "/static/images/daad-germany.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "Programme Fulbright", "description": "Bourse américaine prestigieuse pour études de Master et Doctorat aux États-Unis.", "category": "scholarship", "deadline": "Rolling", "location": "États-Unis", "region": "usa", "apply_url": "https://foreign.fulbrightonline.org/", "image_url": "/static/images/fulbright-usa.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "WAAW Foundation – Femmes en STEM", "description": "Bourses pour les femmes africaines en sciences, technologie, ingénierie et mathématiques.", "category": "scholarship", "deadline": "2026-12-19", "location": "Universités africaines", "region": "africa", "apply_url": "https://waawfoundation.org/scholarships/", "image_url": "/static/images/waaw-women-stem.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "Bourses MEXT (Japon)", "description": "Bourses du gouvernement japonais couvrant tous les frais pour études au Japon.", "category": "scholarship", "deadline": "2026-04-30", "location": "Japon", "region": "global", "apply_url": "https://www.studyinjapan.go.jp/en/smap-stopj-applications-scholarship.html", "image_url": "/static/images/mext-japan.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "Australian Awards Africa", "description": "Programme de bourses australiennes pour Master et formation professionnelle.", "category": "scholarship", "deadline": "2026-05-01", "location": "Australie", "region": "global", "apply_url": "https://www.dfat.gov.au/people-to-people/australia-awards", "image_url": "/static/images/australia-awards.jpg", "featured": 1, "published": 1, "verified": 1},
        {"title": "Tony Elumelu Foundation (TEF)", "description": "Programme d'entrepreneuriat de 5000$ pour les entrepreneurs africains. Formation, mentorat et financement.", "category": "program", "deadline": "2026-03-31", "location": "Afrique", "region": "africa", "apply_url": "https://www.tonyelumelufoundation.org/tef-entrepreneurship-programme", "image_url": "/static/images/tony-elumelu.jpg", "featured": 1, "published": 1, "verified": 1},
    ]
    
    print(f"Migrating {len(opportunities)} opportunities...")
    for opp in opportunities:
        db.execute('''INSERT INTO opportunities 
                     (title, description, category, deadline, location, region, apply_url, image_url, featured, published, verified)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (opp['title'], opp['description'], opp['category'], opp['deadline'],
                   opp['location'], opp['region'], opp['apply_url'], opp['image_url'],
                   opp['featured'], opp['published'], opp['verified']))
    
    projects = [
        {"title": "KivuHealth", "description": "Application mobile de suivi médical pour les communautés rurales du Kivu.", "problem": "Accès limité aux soins de santé dans les zones rurales.", "solution": "Application mobile permettant le suivi à distance des patients.", "technologies": "Flutter, Firebase, Python", "impact": "Plus de 1000 patients suivis", "published": 1, "featured": 1},
        {"title": "EduConnect Kivu", "description": "Plateforme d'apprentissage en ligne pour les étudiants congolais.", "problem": "Manque de ressources éducatives accessibles.", "solution": "Plateforme avec cours vidéo et exercices interactifs.", "technologies": "React, Node.js, PostgreSQL", "impact": "500+ étudiants actifs", "published": 1, "featured": 1},
        {"title": "AgriTech Bukavu", "description": "Système de gestion agricole pour les coopératives locales.", "problem": "Difficultés de gestion et de commercialisation des récoltes.", "solution": "Application de suivi des cultures et marketplace intégrée.", "technologies": "Python, Django, React Native", "impact": "15 coopératives connectées", "published": 1, "featured": 0},
    ]
    
    print(f"Migrating {len(projects)} projects...")
    for proj in projects:
        db.execute('''INSERT INTO projects 
                     (title, description, problem, solution, technologies, impact, published, featured)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (proj['title'], proj['description'], proj['problem'], proj['solution'],
                   proj['technologies'], proj['impact'], proj['published'], proj['featured']))
    
    courses = [
        {"title": "Introduction à la Programmation", "description": "Apprenez les bases de la programmation avec Python.", "category": "programming", "instructor": "Kivu Tech", "duration": "10 heures", "level": "débutant", "published": 1,
         "lessons": [
             {"title": "Variables et Types", "duration": "30 min", "video_url": "https://www.youtube.com/embed/kqtD5dpn9C8"},
             {"title": "Conditions et Boucles", "duration": "45 min", "video_url": "https://www.youtube.com/embed/HZxjr3X0rOc"},
             {"title": "Fonctions", "duration": "40 min", "video_url": "https://www.youtube.com/embed/9Os0o3wzS_I"},
             {"title": "Listes et Dictionnaires", "duration": "50 min", "video_url": "https://www.youtube.com/embed/W8KRzm-HUcc"},
             {"title": "Projet Final", "duration": "60 min", "video_url": "https://www.youtube.com/embed/qH3u0dNlMfE"},
         ]},
        {"title": "Mathématiques pour Programmeurs", "description": "Les concepts mathématiques essentiels pour la programmation.", "category": "mathematics", "instructor": "Kivu Tech", "duration": "8 heures", "level": "intermédiaire", "published": 1,
         "lessons": [
             {"title": "Algèbre de base", "duration": "35 min", "video_url": "https://www.youtube.com/embed/LwCRRUa8yTU"},
             {"title": "Logique booléenne", "duration": "40 min", "video_url": "https://www.youtube.com/embed/gI-qXk7XojA"},
             {"title": "Algorithmes mathématiques", "duration": "50 min", "video_url": "https://www.youtube.com/embed/8hly31xKli0"},
             {"title": "Probabilités", "duration": "45 min", "video_url": "https://www.youtube.com/embed/uzkc-qNVoOk"},
         ]},
    ]
    
    print(f"Migrating {len(courses)} courses with lessons...")
    for course in courses:
        db.execute('''INSERT INTO courses 
                     (title, description, category, instructor, duration, level, published)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (course['title'], course['description'], course['category'],
                   course['instructor'], course['duration'], course['level'], course['published']))
        course_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
        
        for i, lesson in enumerate(course['lessons']):
            db.execute('''INSERT INTO lessons (course_id, title, duration, video_url, order_num)
                         VALUES (?, ?, ?, ?, ?)''',
                      (course_id, lesson['title'], lesson['duration'], lesson['video_url'], i + 1))
    
    blog_posts = [
        {"slug": "comment-postuler-bourses-internationales", "title": "Comment postuler aux bourses internationales", "excerpt": "Guide complet pour réussir vos candidatures aux bourses d'études.", "content": "Voici les étapes essentielles pour maximiser vos chances...", "category": "opportunities", "read_time": 8, "featured": 1, "published": 1},
        {"slug": "introduction-python-debutants", "title": "Introduction à Python pour les débutants", "excerpt": "Premiers pas dans le monde de la programmation avec Python.", "content": "Python est un excellent langage pour commencer à programmer...", "category": "technology", "read_time": 10, "featured": 1, "published": 1},
        {"slug": "top-5-opportunites-afrique-2026", "title": "Top 5 des opportunités pour les jeunes africains en 2026", "excerpt": "Découvrez les meilleures bourses et programmes disponibles.", "content": "Les opportunités sont nombreuses pour les jeunes africains...", "category": "opportunities", "read_time": 6, "featured": 0, "published": 1},
    ]
    
    print(f"Migrating {len(blog_posts)} blog posts...")
    for post in blog_posts:
        db.execute('''INSERT INTO blog_posts 
                     (slug, title, excerpt, content, category, read_time, featured, published, published_at)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))''',
                  (post['slug'], post['title'], post['excerpt'], post['content'],
                   post['category'], post['read_time'], post['featured'], post['published']))
    
    default_content = {
        'hero_title_fr': 'Développeur | Connecteur de Jeunes | Éducateur',
        'hero_subtitle_fr': 'Connecter les jeunes africains aux opportunités mondiales',
        'hero_title_en': 'Developer | Youth Connector | Educator',
        'hero_subtitle_en': 'Connecting African youth to global opportunities',
        'hero_title_sw': 'Msanidi | Muunganishaji wa Vijana | Mwalimu',
        'hero_subtitle_sw': 'Kuunganisha vijana wa Afrika na fursa za kimataifa',
        'metric_youth': '500+',
        'metric_workshops': '25+',
        'metric_projects': '10+',
        'admin_email': 'admin@kivutech.com',
    }
    
    print("Setting default site content...")
    for key, value in default_content.items():
        db.execute('INSERT INTO site_content (key, value) VALUES (?, ?)', (key, value))
    
    db.commit()
    db.close()
    
    print("\nMigration completed successfully!")
    print("Database: kivu_tech.db")

if __name__ == '__main__':
    migrate()
