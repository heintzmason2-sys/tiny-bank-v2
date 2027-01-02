# Tiny-Bank v2

A RESTful banking API built with Python, Flask, SQLAlchemy, and PostgreSQL. Tiny-Bank provides user authentication, JWT-based authorization, and account management with user-level ownership enforcement.

The project demonstrates backend development practices including application factories, database migrations, environment-based configuration, automated testing, containerization, and production deployment.

## Features

### Authentication and Authorization
- User registration and login.
- Secure password hashing.
- JWT-based authentication.
- Token expiration configuration.
- Role-based authorization.
- Protected endpoints requiring authentication.

### Account Management
- Create bank accounts.
- Retrieve individual accounts.
- List accounts belonging to the authenticated user.
- Update account information.
- Close accounts using soft deletion.
- Enforce account ownership.

### Backend Engineering
- Flask application factory pattern.
- SQLAlchemy ORM.
- PostgreSQL database support.
- Flask-Migrate database migrations.
- Structured API error responses.
- Request validation.
- Environment-based configuration.
- Automated testing with pytest.

### Infrastructure
- Docker containerization.
- Docker Compose orchestration.
- PostgreSQL persistent storage.
- Gunicorn production application server.
- Render application hosting.
- Neon managed PostgreSQL database.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Backend programming language |
| Flask | REST API framework |
| SQLAlchemy | Object-relational mapping |
| Flask-SQLAlchemy | Flask database integration |
| Flask-Migrate | Database schema migrations |
| PostgreSQL | Relational database |
| Psycopg 3 | PostgreSQL database driver |
| PyJWT | JSON Web Token authentication |
| Werkzeug | Password hashing |
| pytest | Automated testing |
| Docker | Application containerization |
| Docker Compose | Multi-container orchestration |
| Gunicorn | Production WSGI server |
| Render | Application deployment |
| Neon | Managed PostgreSQL hosting |

---

## Project Architecture

Tiny-Bank uses Flask's application factory pattern to initialize the application, load configuration, register extensions, and register API routes.

The application communicates with PostgreSQL through SQLAlchemy and Psycopg.

### Local Docker Architecture

```text
              Client
                |
                v
          Flask REST API
           (Gunicorn)
                |
                v
            SQLAlchemy
                |
                v
            PostgreSQL
          (Docker Container)
                |
                v
          Persistent Volume
```

### Production Architecture

```text
              Client
                |
                v
             Render
          Flask REST API
                |
                v
            SQLAlchemy
                |
                v
          Neon PostgreSQL
```

---

## Project Structure

```text
tiny-bank-v2/
│
├── tiny_bank_v2/
│   ├── __init__.py
│   ├── config.py
│   ├── extensions.py
│   ├── main.py
│   └── models.py
│
├── migrations/
│   ├── versions/
│   ├── alembic.ini
│   ├── env.py
│   └── script.py.mako
│
├── tests/
│   ├── conftest.py
│   ├── test_accounts.py
│   ├── test_admin.py
│   └── test_auth.py
│
├── .dockerignore
├── .env.example
├── .gitignore
├── app.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
├── start.sh
└── README.md
```

---

## Getting Started

### Prerequisites

- Ubuntu Linux
- Python 3.14
- Git
- Docker Engine
- Docker Compose

### 1. Clone the repository

```bash
git clone https://github.com/heintzmason2-sys/tiny-bank-v2.git

cd tiny-bank-v2
```

### 2. Configure environment variables

Create your environment file from the provided template:

```bash
cp .env.example .env
```

Generate secure application secrets:

```bash
openssl rand -hex 32
```

Generate separate values for `SECRET_KEY` and `JWT_SECRET`.

Edit `.env` and configure:

| Variable | Description |
|---|---|
| SECRET_KEY | Flask application secret |
| JWT_SECRET | JWT signing secret |
| JWT_LIFETIME_SECONDS | JWT expiration time in seconds |
| POSTGRES_USER | PostgreSQL username |
| POSTGRES_PASSWORD | PostgreSQL password |
| POSTGRES_DB | PostgreSQL database name |

Never commit `.env` or expose production credentials.

### 3. Build and start the application

```bash
sudo docker-compose up -d --build
```

This builds the application image and starts the Flask and PostgreSQL containers.

Check container status:

```bash
sudo docker-compose ps
```

PostgreSQL should report a healthy status, and the web service should be running.

### 4. Database migrations

Database migrations are executed automatically by `start.sh` before Gunicorn starts.

To manually inspect migration status:

```bash
sudo docker-compose exec web flask db current
```

To manually apply pending migrations:

```bash
sudo docker-compose exec web flask db upgrade
```

### 5. Verify the API

Test the health endpoint:

```bash
curl -i http://localhost:8000/api/health
```

Expected response:

```json
{
  "status": "ok"
}
```

The API is accessible locally at:

```text
http://localhost:8000
```

### 6. Stop the application

```bash
sudo docker-compose down
```

This stops and removes the containers while preserving the PostgreSQL named volume.

**Warning:** Do not use `docker-compose down -v` unless you intentionally want to delete the associated persistent database volume.

---

## Running Locally Without Docker

Docker is the recommended approach for running the complete application.

For local Python development, create a virtual environment:

```bash
python3 -m venv venv
```

Activate it:

```bash
source venv/bin/activate
```

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Configure the optional SQLite connection in `.env`:

```env
DATABASE_URL=sqlite:///dev.db
```

Initialize the database migrations:

```bash
flask db upgrade
```

Run the development application:

```bash
flask --app app run
```

---

## API Endpoints

The API uses the `/api` prefix.

### Health

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| GET | `/api/health` | Application health check | No |

### Authentication

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| POST | `/api/register` | Register a new user | No |
| POST | `/api/login` | Authenticate a user and obtain a JWT | No |

### Accounts

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| POST | `/api/accounts` | Create an account | Required |
| GET | `/api/accounts` | Retrieve the authenticated user's accounts | Required |
| GET | `/api/accounts/<account_id>` | Retrieve an individual account | Required |
| PATCH | `/api/accounts/<account_id>` | Update account information | Required |
| DELETE | `/api/accounts/<account_id>` | Close an account | Required |

Account ownership is enforced by the API. Authenticated users can only manage accounts belonging to their own user identity.

Account closure uses soft deletion, preserving the account record rather than physically deleting it.

### Authentication Headers

Protected endpoints require a valid JWT:

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

The login endpoint returns an access token that can be used for subsequent authenticated requests.

---

## Database

Tiny-Bank uses SQLAlchemy ORM for database interactions.

### Models

**User**
- User ID
- Email
- Username
- Password hash
- Role
- Creation timestamp

**Account**
- Account ID
- Account number
- Account name
- Account type
- Balance
- Status
- User ownership
- Creation timestamp
- Update timestamp

### Migrations

Database schema changes are managed using Flask-Migrate and Alembic.

To generate a migration after modifying database models:

```bash
flask db migrate -m "describe your changes"
```

Apply migrations:

```bash
flask db upgrade
```

---

## Automated Testing

Tiny-Bank uses pytest for automated testing.

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the complete test suite:

```bash
python -m pytest -v
```

The test suite covers:

- User registration and authentication.
- Password hashing.
- JWT authentication and authorization.
- Account ownership enforcement.
- Account creation and updates.
- Account closure.
- Input validation.
- Error handling.
- Administrative access restrictions.

Tests use an isolated SQLite database to avoid modifying the application's development or production database.

---

## Production Deployment

Tiny-Bank is designed to run as a containerized Flask application on Render with Neon providing managed PostgreSQL hosting.

### Deployment Components

| Service | Responsibility |
|---|---|
| Render | Hosts the Flask API |
| Neon | Provides managed PostgreSQL |
| Gunicorn | Runs the production Flask application |

### Render Environment Variables

Configure the following environment variables in Render:

```env
SECRET_KEY=your-production-secret
JWT_SECRET=your-production-jwt-secret
JWT_LIFETIME_SECONDS=3600
DATABASE_URL=your-neon-database-connection-string
```

The Neon connection string should use the Psycopg 3 SQLAlchemy format:

```text
postgresql+psycopg://USER:PASSWORD@HOST/DATABASE?sslmode=require
```

Use the existing Neon database connection string when deploying updates to the same database.

Do not place database credentials or production secrets in GitHub.

### Production Configuration

The application uses a dedicated production configuration.

Production requires:
- A configured Flask secret key.
- A configured JWT signing secret.
- A positive JWT lifetime.
- A valid PostgreSQL database connection.

The Docker startup script applies database migrations before launching Gunicorn.

---

## Security Considerations

Security measures implemented in Tiny-Bank include:

- Password hashing rather than plaintext password storage.
- JWT-based authentication.
- JWT expiration.
- Role-based authorization.
- Account ownership enforcement.
- Input validation.
- Generic authentication failure responses.
- Environment-based secret management.
- Production configuration validation.
- Database persistence.

This project is an educational backend engineering project and is not intended to serve as a production banking platform or handle real financial transactions.

---

## Current Project Scope

Tiny-Bank v2 focuses on authentication, authorization, and personal bank account management.

Current functionality includes:
- User registration and login.
- Account creation and retrieval.
- Account updates.
- Account closure.
- User-level account ownership.

Payment processing, money transfers, debit cards, lending, and real financial institution integrations are outside the current project scope.

---

## Author

Developed as a backend engineering project to demonstrate Python development, REST API design, database management, authentication, automated testing, containerization, and cloud deployment.