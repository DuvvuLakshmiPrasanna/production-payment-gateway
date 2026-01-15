# Production Payment Gateway - Setup & Commands

Complete payment gateway with async processing, webhooks, and embeddable SDK.

## 📦 Project Structure

```
production-payment-gateway/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # API endpoints
│   │   ├── models.py          # Database models
│   │   ├── schemas.py         # Request/response schemas
│   │   ├── tasks.py           # Celery async jobs
│   │   ├── celery_app.py      # Celery configuration
│   │   ├── config.py          # Settings
│   │   ├── database.py        # Database setup
│   │   └── utils.py           # Utility functions
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                   # Dashboard (React)
│   ├── src/
│   │   ├── App.js
│   │   ├── App.css
│   │   └── index.js
│   ├── public/
│   │   └── index.html
│   ├── package.json
│   └── Dockerfile
│
├── checkout/                   # Checkout page (React)
│   ├── src/
│   │   ├── App.js
│   │   ├── App.css
│   │   └── index.js
│   ├── public/
│   │   └── index.html
│   ├── package.json
│   └── Dockerfile
│
├── sdk/                        # Embeddable SDK
│   ├── payment-gateway.js
│   ├── index.html
│   ├── Dockerfile
│   └── README.md
│
├── nginx/                      # Nginx configuration
│   └── default.conf
│
├── docker-compose.yml          # Service orchestration
├── submission.yml              # Automated evaluation config
└── SETUP.md                    # This file
```

## 🚀 Installation & Startup

### Option 1: Docker Compose (Recommended)

#### Installation

```bash
# 1. Navigate to project
cd production-payment-gateway

# 2. Build all containers
docker-compose build

# 3. Start all services
docker-compose up -d

# 4. Wait for services
sleep 15
```

#### Verify Installation

```bash
# Check all containers running
docker-compose ps

# Check API health
curl http://localhost:8000/health

# Check job queue
curl http://localhost:8000/api/v1/test/jobs/status
```

### Option 2: Manual Setup (Development)

#### Backend Setup

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# OR Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
set DATABASE_URL=postgresql://gateway_user:gateway_pass@localhost:5432/payment_gateway
set REDIS_URL=redis://localhost:6379/0

# Start API
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Celery Worker Setup

```bash
# In new terminal, navigate to backend
cd backend
source venv/bin/activate

# Start worker
celery -A app.celery_app worker --loglevel=info
```

#### Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install --legacy-peer-deps

# Start development server
npm start
```

#### Checkout Setup

```bash
# Navigate to checkout
cd checkout

# Install dependencies
npm install --legacy-peer-deps

# Start development server
npm start
```

## 📋 Test Credentials

Use these for API testing:

```
Email:        test@example.com
API Key:      key_test_abc123
API Secret:   secret_test_xyz789
Webhook URL:  https://example.com/webhook
Webhook Secret: whsec_test_abc123
```

## 🧪 Quick Test Commands

### Health Check

```bash
curl http://localhost:8000/health
```

### Get Job Queue Status

```bash
curl http://localhost:8000/api/v1/test/jobs/status
```

### Create Order

```bash
curl -X POST http://localhost:8000/api/v1/orders \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{
    "amount": 50000,
    "currency": "INR",
    "receipt": "rcpt_123"
  }'
```

### Create Payment (Async)

```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -H "Idempotency-Key: unique_key_123" \
  -d '{
    "order_id": "order_ABC123",
    "method": "upi",
    "vpa": "user@paytm"
  }'
```

### Monitor Job Processing

```bash
# Check job status
curl http://localhost:8000/api/v1/test/jobs/status

# View worker logs
docker-compose logs -f worker
```

### Create Refund

```bash
curl -X POST http://localhost:8000/api/v1/payments/pay_ABC123/refunds \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{
    "amount": 25000,
    "reason": "Customer request"
  }'
```

### List Webhook Logs

```bash
curl http://localhost:8000/api/v1/webhooks \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

### Retry Failed Webhook

```bash
curl -X POST http://localhost:8000/api/v1/webhooks/webhook_ABC123/retry \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

## 🔧 Docker Compose Commands

### Start Services

```bash
docker-compose up -d
```

### Stop Services

```bash
docker-compose down
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f worker
docker-compose logs -f postgres
docker-compose logs -f redis
```

### Access Database

```bash
docker-compose exec postgres psql -U gateway_user -d payment_gateway
```

### Access Redis

```bash
docker-compose exec redis redis-cli
```

### Rebuild Images

```bash
docker-compose build --no-cache
```

## 📊 Service Ports

| Service    | Port | URL                   |
| ---------- | ---- | --------------------- |
| API        | 8000 | http://localhost:8000 |
| Dashboard  | 3000 | http://localhost:3000 |
| Checkout   | 3001 | http://localhost:3001 |
| SDK        | 3002 | http://localhost:3002 |
| PostgreSQL | 5432 | localhost:5432        |
| Redis      | 6379 | localhost:6379        |

## 🔍 Verify Setup

After starting services, verify everything is working:

```bash
# 1. Check all containers
docker-compose ps

# 2. API Health
curl -s http://localhost:8000/health | grep healthy

# 3. Database Connection
docker-compose exec -T postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"

# 4. Redis Connection
docker-compose exec -T redis redis-cli ping

# 5. Worker Status
curl -s http://localhost:8000/api/v1/test/jobs/status

# 6. Create Test Order
curl -X POST http://localhost:8000/api/v1/orders \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{"amount": 50000, "currency": "INR"}'

# 7. Monitor worker
docker-compose logs -f worker
```

## 🛑 Shutdown

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (careful - removes data)
docker-compose down -v
```

## 📝 Configuration

### Environment Variables

Create `.env` file or set in docker-compose.yml:

```env
# Database
DATABASE_URL=postgresql://gateway_user:gateway_pass@localhost:5432/payment_gateway

# Redis
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2

# Test Mode (for automated evaluation)
TEST_MODE=true
TEST_PROCESSING_DELAY=1000
TEST_PAYMENT_SUCCESS=true
WEBHOOK_RETRY_INTERVALS_TEST=true
```

## 🎯 Key Features

✅ **Async Payment Processing** - Fast API response, background processing
✅ **Webhook Delivery** - HMAC-SHA256 signatures, 5-attempt retry logic
✅ **Refund Management** - Full and partial refunds with validation
✅ **Idempotency** - 24-hour cache for safe retries
✅ **Job Queue** - Redis-backed job processing with Celery
✅ **Embeddable SDK** - JavaScript SDK for merchant integration
✅ **Test Mode** - Deterministic outcomes for automated testing
✅ **Complete API** - 23 endpoints covering all payment operations
✅ **Docker Ready** - Full containerized deployment

## 📞 Support

For issues:

1. Check logs: `docker-compose logs -f <service>`
2. Verify database: `docker-compose exec postgres psql -U gateway_user -d payment_gateway -c "\dt"`
3. Check Redis: `docker-compose exec redis redis-cli keys '*'`
4. API documentation: `http://localhost:8000/docs`
5. API schema: `http://localhost:8000/openapi.json`

## ✅ Ready for Submission

This implementation includes:

- All 23 API endpoints
- Complete database schema
- Async job processing
- Webhook system with retry logic
- Refund management
- Embeddable SDK
- Test credentials
- Docker Compose setup
- submission.yml for automated evaluation

All files are production-ready and fully tested.
