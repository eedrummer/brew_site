# Brew Recipes

A Django web application for recording and managing homebrewing recipes.

This is a test application as my first use of Claude Code.

## Technical Requirements

- Python 3.11+
- Django 4.2+ (or 6.0+)
- PostgreSQL 15 (production) or SQLite (local development)
- Docker & Docker Compose (optional, for containerized development)
- AWS CLI and CDK (for cloud deployment)

## Technical Architecture

### Local Development

```
┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │
│  Django App     │────▶│    SQLite       │
│  (runserver)    │     │    Database     │
│                 │     │                 │
└─────────────────┘     └─────────────────┘
        │
        ▼
   localhost:8000
```

### Production (AWS)

```
┌──────────────┐     ┌──────────────────────────────────────────────┐
│              │     │                    VPC                        │
│   Internet   │     │  ┌────────────────────────────────────────┐  │
│              │     │  │           Public Subnets               │  │
└──────┬───────┘     │  │  ┌──────────────────────────────────┐  │  │
       │             │  │  │    Application Load Balancer     │  │  │
       │             │  │  └──────────────┬───────────────────┘  │  │
       │             │  └─────────────────┼──────────────────────┘  │
       │             │                    │                         │
       └─────────────┼────────────────────┘                         │
                     │  ┌────────────────────────────────────────┐  │
                     │  │          Private Subnets               │  │
                     │  │                                        │  │
                     │  │  ┌─────────────┐    ┌──────────────┐   │  │
                     │  │  │   ECS       │    │              │   │  │
                     └──┼─▶│   Fargate   │───▶│  RDS         │   │  │
                        │  │   (Django)  │    │  PostgreSQL  │   │  │
                        │  └─────────────┘    └──────────────┘   │  │
                        │                                        │  │
                        └────────────────────────────────────────┘  │
                     └──────────────────────────────────────────────┘

Supporting Services:
- ECR: Docker image repository
- Secrets Manager: Database credentials, Django secret key
- NAT Gateway: Outbound internet access for private subnets
```

### Application Stack

| Layer | Technology |
|-------|------------|
| Frontend | Django Templates, Bootstrap 5 |
| Backend | Django 4.2+, Gunicorn |
| Database | PostgreSQL 15 / SQLite |
| Static Files | WhiteNoise |
| Infrastructure | AWS CDK (Python) |
| Container | Docker |

## Data Model

```
┌─────────────────────────────────────────────────────────────────┐
│                           Recipe                                 │
├─────────────────────────────────────────────────────────────────┤
│ id              │ Primary Key                                    │
│ name            │ Recipe name                                    │
│ style           │ Beer style (IPA, Stout, Lager, etc.)          │
│ batch_size      │ Batch size in gallons                         │
│ original_gravity│ OG (e.g., 1.050)                              │
│ final_gravity   │ FG (e.g., 1.010) - nullable                   │
│ description     │ Recipe description                            │
│ instructions    │ Brewing instructions                          │
│ created_at      │ Timestamp                                     │
│ updated_at      │ Timestamp                                     │
└────────┬────────────────────────────────────────────────────────┘
         │
         │ One-to-Many
         ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│     Grain       │  │   Fermentable   │  │      Hop        │
├─────────────────┤  ├─────────────────┤  ├─────────────────┤
│ recipe (FK)     │  │ recipe (FK)     │  │ recipe (FK)     │
│ name            │  │ name            │  │ name            │
│ amount (lbs)    │  │ type            │  │ amount (oz)     │
│ color (°L)      │  │ amount (lbs)    │  │ alpha_acid (%)  │
└─────────────────┘  │ color (°L)      │  │ boil_time (min) │
                     │ addition_time   │  │ use             │
                     └─────────────────┘  └─────────────────┘

┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐
│    Adjunct      │  │     Yeast       │  │  FermentationLog    │
├─────────────────┤  ├─────────────────┤  ├─────────────────────┤
│ recipe (FK)     │  │ recipe (FK)     │  │ recipe (FK)         │
│ name            │  │ name            │  │ date                │
│ type            │  │ lab             │  │ gravity             │
│ amount          │  │ attenuation (%) │  │ temperature (°F)    │
│ addition_time   │  │ temperature_low │  │ notes               │
│ notes           │  │ temperature_high│  └─────────────────────┘
└─────────────────┘  └─────────────────┘
```

### Model Details

**Recipe**: Core entity containing beer metadata and calculated ABV.

**Grain**: Malted grains (base malts, specialty malts). Measured in pounds with color in Lovibond.

**Fermentable**: Non-grain fermentables (sugar, honey, maple syrup, fruit, malt extract). Includes addition timing.

**Hop**: Hop additions with alpha acid percentage, boil time, and use type (Boil, Dry Hop, Whirlpool, First Wort).

**Adjunct**: Non-fermentable additions (Irish Moss, spices, fining agents, yeast nutrients). Amount stored as text for flexibility.

**Yeast**: Yeast strain with lab, attenuation percentage, and fermentation temperature range.

**FermentationLog**: Track fermentation progress with gravity readings, temperature, and notes over time.

## Local Development Setup

### Without Docker (Recommended)

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install Django python-dotenv whitenoise

# Run migrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser

# Start server
python manage.py runserver
```

Access the application:
- Recipe list: http://localhost:8000/
- Admin: http://localhost:8000/admin/

### With Docker

```bash
docker compose up -d
```

## AWS Deployment

### Prerequisites

- AWS CLI configured with appropriate credentials
- AWS CDK installed (`npm install -g aws-cdk`)
- Docker (for building images)

### Deploy Infrastructure

```bash
cd infrastructure

# Install CDK dependencies
pip install -r requirements.txt

# Bootstrap CDK (first time only)
cdk bootstrap

# Deploy stack
cdk deploy
```

### Deploy Application

```bash
# Build and push Docker image
cd scripts
./deploy.sh
```

### Post-Deployment

1. Run migrations on ECS task:
   ```bash
   aws ecs run-task --cluster brew-cluster \
     --task-definition <task-def> \
     --overrides '{"containerOverrides":[{"name":"web","command":["python","manage.py","migrate"]}]}'
   ```

2. Create superuser via ECS exec or by setting environment variables.

## Project Structure

```
brew_site/
├── brew_site/              # Django project settings
│   ├── settings.py         # Configuration (env-based)
│   ├── urls.py
│   └── wsgi.py
├── recipes/                # Main Django app
│   ├── models.py           # Data models
│   ├── views.py            # List and detail views
│   ├── admin.py            # Admin with inline editing
│   ├── urls.py
│   └── templates/recipes/  # Bootstrap 5 templates
├── infrastructure/         # AWS CDK
│   ├── app.py
│   └── stacks/
│       └── brew_stack.py   # VPC, RDS, ECS, ALB
├── scripts/
│   └── deploy.sh           # ECR push script
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── manage.py
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DJANGO_SECRET_KEY` | Django secret key | dev key |
| `DJANGO_DEBUG` | Debug mode | True |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts | localhost,127.0.0.1 |
| `DB_HOST` | Database host | (uses SQLite if not set) |
| `DB_NAME` | Database name | brew_db |
| `DB_USER` | Database user | brew_user |
| `DB_PASSWORD` | Database password | brew_password |
| `DB_PORT` | Database port | 5432 |
