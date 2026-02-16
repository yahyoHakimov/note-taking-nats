# Markdown Notes - Modular Monolith with NATS

Note-taking application with markdown support, built using modular monolith architecture and NATS messaging.

## Architecture

- **Modular Monolith**: Single deployment, loosely coupled modules
- **NATS Messaging**: Pub/Sub and Request-Reply patterns
- **Event-Driven**: Async background processing

## Features

- User authentication (JWT)
- Create, edit, delete notes
- Markdown → HTML rendering
- File upload (.md files)
- Auto grammar checking (via NATS events)
- Search notes
- Modern responsive UI

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy
- **Database**: PostgreSQL
- **Messaging**: NATS
- **Frontend**: Vanilla HTML/CSS/JS

## Modules
```
app/
├── core/           # NATS client, events
├── modules/
│   ├── auth/       # Authentication
│   ├── notes/      # Notes CRUD
│   └── grammar/    # Grammar checking
```

## Quick Start

### With Docker (Recommended)
```bash
# 1. Clone & setup
git clone https://github.com/yahyoHakimov/note-taking-nats.git
cd markdown-notes-nats

# 2. Create .env
cp .env.example .env

# Generate secret key
python -c "import secrets; print(secrets.token_hex(32))"
# Add to .env

# 3. Run
docker-compose up --build
```

Open: http://localhost:8000

### Manual Setup
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start services
docker run --name notes-nats -p 4222:4222 -d nats:2.12-alpine
docker run --name notes-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=notes_nats_db -p 5436:5432 -d postgres:16-alpine

# 3. Create .env
cp .env.example .env
# Edit DATABASE_URL and SECRET_KEY

# 4. Run app
uvicorn app.main:app --reload
```

## NATS Communication

### Request-Reply (Synchronous)
```
HTTP → API Gateway → NATS Request → Handler → Response
```

### Pub/Sub (Asynchronous)
```
Event: Note Created → NATS Publish → Grammar Module → Auto Check
```

## API Endpoints

### Authentication
- `POST /auth/signup` - Register
- `POST /auth/login` - Login
- `GET /auth/me` - Current user

### Notes
- `POST /notes/` - Create note
- `GET /notes/` - List notes (with search)
- `GET /notes/{id}` - Get note
- `GET /notes/{id}/html` - Get rendered HTML
- `PUT /notes/{id}` - Update note
- `DELETE /notes/{id}` - Delete note
- `POST /notes/upload` - Upload .md file
- `POST /notes/{id}/grammar` - Check grammar

## NATS Events

### Commands (Request-Reply)
- `auth.signup`, `auth.login`, `auth.verify`
- `notes.create`, `notes.list`, `notes.get`, `notes.update`, `notes.delete`
- `grammar.check`

### Events (Pub/Sub)
- `events.note.created` → Triggers auto grammar check
- `events.note.updated`
- `events.note.deleted`
- `events.grammar.checked`

## Development
```bash
# Watch logs
docker-compose logs -f api

# Check NATS
docker exec -it notes-nats nats sub ">"

# Database
docker exec -it notes-postgres psql -U postgres -d notes_nats_db
```