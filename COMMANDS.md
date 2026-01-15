# Complete Setup & Command Reference

## 🚀 Installation Commands

### Step 1: Initial Setup

```bash
# Navigate to project directory
cd production-payment-gateway

# Build all Docker images
docker-compose build
```

### Step 2: Start Services

```bash
# Start all services in background
docker-compose up -d

# Wait for services to initialize (15 seconds)
# Services: PostgreSQL, Redis, API, Worker, Dashboard, Checkout, SDK
```

### Step 3: Verify Installation

```bash
# List all running containers
docker-compose ps

# Check API health status
curl http://localhost:8000/health

# Check job queue status
curl http://localhost:8000/api/v1/test/jobs/status

# Verify database connection
docker-compose exec -T postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"

# Verify Redis connection
docker-compose exec -T redis redis-cli ping
```

---

## 🧪 Test & Verification Commands

### Quick Health Checks

```bash
# Health check
curl http://localhost:8000/health

# Job queue status
curl http://localhost:8000/api/v1/test/jobs/status

# All containers running
docker-compose ps
```

### API Testing (Step-by-Step)

#### 1. Create Order

```bash
curl -X POST http://localhost:8000/api/v1/orders \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{
    "amount": 50000,
    "currency": "INR",
    "receipt": "test_receipt_123"
  }'
```

**Expected Response:**

```json
{
  "id": "order_ABC123",
  "amount": 50000,
  "currency": "INR",
  "receipt": "test_receipt_123"
}
```

#### 2. Create Payment (Async Job)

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

**Expected Response:**

```json
{
  "id": "pay_ABC123",
  "order_id": "order_ABC123",
  "amount": 50000,
  "status": "pending",
  "method": "upi",
  "created_at": "2026-01-15T16:30:00Z"
}
```

#### 3. Check Job Queue

```bash
curl http://localhost:8000/api/v1/test/jobs/status
```

**Expected Response:**

```json
{
  "pending": 0,
  "processing": 0,
  "completed": 1,
  "failed": 0,
  "worker_status": "running"
}
```

#### 4. View Payment Status (Poll)

```bash
# Wait a few seconds, then check payment status
sleep 3

curl http://localhost:8000/api/v1/payments/pay_ABC123 \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

**Expected Response:**

```json
{
  "id": "pay_ABC123",
  "status": "success",
  "method": "upi",
  "amount": 50000
}
```

#### 5. Create Refund

```bash
curl -X POST http://localhost:8000/api/v1/payments/pay_ABC123/refunds \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{
    "amount": 25000,
    "reason": "Customer requested refund"
  }'
```

**Expected Response:**

```json
{
  "id": "rfnd_ABC123",
  "payment_id": "pay_ABC123",
  "amount": 25000,
  "status": "pending",
  "created_at": "2026-01-15T16:35:00Z"
}
```

#### 6. List Webhook Logs

```bash
curl http://localhost:8000/api/v1/webhooks?limit=10&offset=0 \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

**Expected Response:**

```json
{
  "data": [
    {
      "id": "wh_ABC123",
      "event": "payment.success",
      "status": "success",
      "attempts": 1,
      "created_at": "2026-01-15T16:30:05Z"
    }
  ],
  "total": 1,
  "limit": 10,
  "offset": 0
}
```

---

## 📊 Monitoring & Debugging Commands

### View Logs

```bash
# View all service logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f api          # FastAPI server
docker-compose logs -f worker       # Celery worker
docker-compose logs -f postgres     # Database
docker-compose logs -f redis        # Cache/broker
```

### Database Access

```bash
# Connect to database
docker-compose exec postgres psql -U gateway_user -d payment_gateway

# Inside psql, useful commands:
# \dt                    - List all tables
# SELECT * FROM "Order"; - View orders
# SELECT * FROM "Payment"; - View payments
# \q                    - Exit
```

### Redis Access

```bash
# Connect to Redis
docker-compose exec redis redis-cli

# Inside redis-cli, useful commands:
# KEYS *                        - List all keys
# GET key_name                  - Get value
# HGETALL merchant:id           - Get hash data
# LLEN queue_name               - Queue length
# QUIT                          - Exit
```

### Container Management

```bash
# Stop all services (keep data)
docker-compose stop

# Start stopped services
docker-compose start

# Stop and remove containers (keep data)
docker-compose down

# Stop and remove everything (DELETE ALL DATA)
docker-compose down -v

# Rebuild specific service
docker-compose build --no-cache api

# View container resource usage
docker stats
```

---

## 🔧 Common Operations

### Reset Database

```bash
# Stop services
docker-compose down -v

# Start fresh
docker-compose up -d

# Wait for initialization
sleep 15
```

### Restart Worker (if stuck)

```bash
# Restart worker service
docker-compose restart worker

# View worker logs
docker-compose logs -f worker
```

### Force Process Job

```bash
# Check pending jobs
curl http://localhost:8000/api/v1/test/jobs/status

# Worker automatically processes - if stuck:
docker-compose restart worker
```

### Test Webhook Delivery

```bash
# Configure webhook first (requires dashboard or API call)

# Send test webhook
curl -X POST http://localhost:8000/api/v1/test/webhook/send \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{
    "event": "payment.success",
    "payload": {"message": "test"}
  }'
```

### Retry Failed Webhook

```bash
# Get webhook logs
curl http://localhost:8000/api/v1/webhooks \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"

# Retry specific webhook
curl -X POST http://localhost:8000/api/v1/webhooks/wh_ABC123/retry \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

---

## 📋 Test Credentials

```
API Key:        key_test_abc123
API Secret:     secret_test_xyz789
Webhook Secret: whsec_test_abc123
Email:          test@example.com
```

---

## 🌐 Service URLs

| Service              | URL                                |
| -------------------- | ---------------------------------- |
| API                  | http://localhost:8000              |
| Dashboard            | http://localhost:3000              |
| Checkout             | http://localhost:3001              |
| SDK                  | http://localhost:3002              |
| API Docs (Swagger)   | http://localhost:8000/docs         |
| API Schema (OpenAPI) | http://localhost:8000/openapi.json |

---

## ✅ Verification Checklist

- [ ] All containers running: `docker-compose ps`
- [ ] API responding: `curl http://localhost:8000/health`
- [ ] Database connected: `curl localhost:8000/api/v1/test/jobs/status`
- [ ] Worker running: `docker-compose logs worker | grep "started"`
- [ ] Create test order works
- [ ] Payment processing works (check job status)
- [ ] Webhook logs created
- [ ] Refund creation works

---

## 🆘 Troubleshooting

### API Not Responding

```bash
# Check if container is running
docker-compose ps

# Check logs for errors
docker-compose logs api

# Restart API
docker-compose restart api
```

### Database Connection Failed

```bash
# Check PostgreSQL container
docker-compose ps postgres

# Check database logs
docker-compose logs postgres

# Restart database
docker-compose restart postgres

# Verify connection
docker-compose exec -T postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"
```

### Worker Not Processing Jobs

```bash
# Check worker container
docker-compose ps worker

# Check worker logs
docker-compose logs -f worker

# Restart worker
docker-compose restart worker
```

### Redis Connection Error

```bash
# Test Redis connection
docker-compose exec -T redis redis-cli ping

# Restart Redis
docker-compose restart redis
```

### High Memory Usage

```bash
# Check resource usage
docker stats

# Clean up unused Docker resources
docker-compose down -v
docker system prune -a -f
```

---

## 📞 Need Help?

1. Check logs: `docker-compose logs -f <service_name>`
2. Verify database: `docker-compose exec postgres psql -U gateway_user -d payment_gateway -c "\dt"`
3. Check Redis: `docker-compose exec redis redis-cli keys '*'`
4. View API docs: http://localhost:8000/docs
5. Monitor worker: `docker-compose logs -f worker`
