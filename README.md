## Run with Docker Compose

### Prerequisites
- Ubuntu Linux
- Docker Engine
- Docker Compose
- Git

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd tiny-bank-v2
```

### 2. Configure environment variables

Create a `.env` file in the project root and configure the required environment variables:

- `SECRET_KEY`
- `JWT_SECRET`
- `JWT_LIFETIME_SECONDS`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`

Do not commit your `.env` file because it contains sensitive credentials.

### 3. Build and start the containers

```bash
sudo docker-compose up -d --build
```

This builds the Flask application image and starts the Flask and PostgreSQL containers in the background.

Check that the containers are running:

```bash
sudo docker-compose ps
```

### 4. Run database migrations

```bash
sudo docker-compose exec web flask db upgrade
```

This applies the existing database migrations to PostgreSQL.

### 5. Test the API

Check the health endpoint:

```bash
curl -i http://localhost:8000/api/health
```

A successful response should return:

```json
{
  "status": "ok"
}
```

The API is now available at:

`http://localhost:8000`

You can use the API endpoints to register, log in, and manage bank accounts.

### 6. Stop the containers

```bash
sudo docker-compose down
```

The PostgreSQL named volume is preserved when using this command, so your database data remains available when the containers are started again.