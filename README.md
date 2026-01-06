# Kivu Tech

**Kivu Tech** is a multilingual Flask platform connecting African students to international opportunities. Built by Fariji B Medard from Bukavu, Democratic Republic of Congo.

## Features

- **Opportunities Hub**: Scholarships, fellowships, programs, hackathons, and internships
- **Portfolio**: Showcase of tech projects with case studies
- **Free Learning Platform**: Video courses for mathematics and programming
- **Blog**: Articles on technology, education, and career development
- **Developers Community**: Directory of developers with profile submission and approval workflow
- **Multilingual Support**: French (default), English, and Swahili
- **Admin Dashboard**: Full content management without code editing

## Tech Stack

- **Backend**: Python 3.11 + Flask
- **Database**: SQLite (development) / Azure SQL (production)
- **Templates**: Jinja2
- **Styling**: Custom CSS with dark/light mode
- **Security**: CSRF protection, password hashing (werkzeug)
- **Cloud**: Microsoft Azure SQL Database ready

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Medard30/kivu-tech.git
cd kivu-tech/kivu-tech-flask
```

### 2. Create Virtual Environment (Optional but Recommended)

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and edit it:

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
# Generate a secure secret key
SESSION_SECRET=your-secure-secret-key-here

# Admin credentials for /admin dashboard
ADMIN_USERNAME=your-admin-username
ADMIN_PASSWORD=your-secure-password

# Optional: Custom database path
# DATABASE_PATH=./kivu_tech.db
```

**Generate a secure secret key:**
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 5. Initialize the Database

The database will be automatically created on first run. To populate with sample data:

```bash
python migrate_data.py
```

### 6. Run the Application

```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Admin Dashboard

Access the admin panel at `/admin/login` with your configured credentials.

### Admin Features:
- **Opportunities**: Create, edit, publish/unpublish opportunities
- **Projects**: Manage portfolio projects with case studies
- **Courses**: Add video courses with lessons
- **Blog**: Write and publish articles
- **Developers**: Approve/reject community submissions
- **Site Content**: Edit homepage text and settings
- **Feedback**: View user ratings and comments

## Project Structure

```
kivu-tech-flask/
├── app.py              # Main Flask application
├── db.py               # Database abstraction (SQLite/Azure SQL)
├── models.py           # Database models
├── migrate_data.py     # Sample data migration
├── migrate_to_azure.py # SQLite to Azure SQL migration
├── requirements.txt    # Python dependencies
├── .env.example        # Environment template
├── .gitignore          # Git ignore rules
├── templates/          # Jinja2 HTML templates
│   ├── base.html
│   ├── home.html
│   ├── about.html
│   ├── portfolio.html
│   ├── opportunities.html
│   ├── learn.html
│   ├── blog.html
│   ├── developers.html
│   └── admin/          # Admin dashboard templates
└── static/
    ├── css/
    │   ├── style.css   # Public site styles
    │   └── admin.css   # Admin dashboard styles
    ├── js/
    └── images/
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SESSION_SECRET` | Yes | Flask session encryption key |
| `ADMIN_USERNAME` | Yes | Admin login username |
| `ADMIN_PASSWORD` | Yes | Admin login password |
| `AZURE_SQL_SERVER` | No | Azure SQL server (e.g., myserver.database.windows.net) |
| `AZURE_SQL_DATABASE` | No | Azure SQL database name |
| `AZURE_SQL_USERNAME` | No | Azure SQL login username |
| `AZURE_SQL_PASSWORD` | No | Azure SQL login password |

## Azure SQL Database (Production)

For production deployment with Microsoft Azure:

1. Create an Azure SQL Database in the Azure Portal
2. Set all four Azure environment variables
3. Run the migration script to transfer data:

```bash
python migrate_to_azure.py
```

The application automatically uses Azure SQL when all credentials are set, and falls back to SQLite if unavailable.

## Security Notes

1. **Never commit `.env`** - It contains sensitive credentials
2. **Change default passwords** - Use strong, unique passwords
3. **Generate unique SESSION_SECRET** - Each deployment should have its own
4. **CSRF Protection** - All forms include CSRF tokens
5. **Input Sanitization** - User inputs are sanitized to prevent XSS

## Multilingual Support

The platform supports three languages:
- **French (fr)** - Default
- **English (en)**
- **Swahili (sw)**

Users can switch languages via the language selector in the navigation.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is open source and available under the MIT License.

## Contact

**Fariji B Medard**
- Email: joemedard6@gmail.com
- GitHub: [@Medard30](https://github.com/Medard30)
- Location: Bukavu, Democratic Republic of Congo

---

*Connecting African youth to global opportunities through technology and education.*
