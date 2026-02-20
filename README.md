# TempleSeva - Temple Donation & Accounting Platform

A comprehensive SaaS-ready backend platform for temple donation management, accounting automation, and compliance reporting.

## Features

- **Receipt OCR**: Automated extraction of donation data from handwritten receipts
- **Bank Import**: Multi-bank CSV import with transaction matching
- **Categorization**: Rule-based automatic donation categorization
- **Reconciliation**: Bank statement reconciliation engine
- **Excel Reports**: Income Tax-ready multi-sheet Excel generation
- **Dashboard**: Real-time statistics and visualizations
- **Audit Trail**: Comprehensive logging of all actions
- **Donor Management**: Complete donor profile and history tracking

## Tech Stack

- **Framework**: FastAPI (async Python)
- **Database**: PostgreSQL with SQLAlchemy
- **Cache**: Redis
- **Message Queue**: RabbitMQ (or Kafka)
- **OCR**: Google Cloud Vision API
- **Storage**: Configurable (Local/S3/Supabase)

## Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Environment Configuration**:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Database Setup**:
   ```bash
   alembic upgrade head
   ```

4. **Run Application**:
   ```bash
   uvicorn app.main:app --reload
   ```

5. **Run Workers**:
   ```bash
   celery -A app.workers.celery_app worker --loglevel=info
   ```

## Development

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest

# Format code
black app/
isort app/

# Type checking
mypy app/
```

## API Documentation

Once running, access:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## License

Proprietary - ISKCON Temple Management
