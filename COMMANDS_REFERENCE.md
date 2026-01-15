# COMPLETE INSTALLATION & COMMAND GUIDE

## 🎯 Clean Project Structure

Your project now has minimal, essential files only:

```
production-payment-gateway/
├── backend/              # FastAPI backend code
├── frontend/             # Dashboard (React)
├── checkout/             # Checkout page (React)
├── sdk/                  # Embeddable SDK
├── nginx/                # Nginx config
├── worker/               # Worker dockerfile
├── tests/                # Test files
├── docker-compose.yml    # Service orchestration
├── submission.yml        # Automated evaluation config
├── README.md             # Quick overview
├── SETUP.md              # Installation guide
├── COMMANDS.md           # All commands (this file)
└── .gitignore            # Git ignore
```

**Total: 13 files/folders (down from 30+)**

---

## 📦 INSTALLATION COMMANDS

### Step 1: Build Docker Images

```bash
cd production-payment-gateway
docker-compose build
```

### Step 2: Start All Services

```bash
docker-compose up -d
```

### Step 3: Wait for Services

```bash
sleep 15
```

### Full Installation (One Command)

```bash
cd production-payment-gateway && docker-compose build && docker-compose up -d && sleep 15 && curl http://localhost:8000/health
```

---

## ✅ VERIFICATION COMMANDS (Run After Installation)

### Check All Services Running

```bash
docker-compose ps
```

**Expected:** 7 containers running (postgres, redis, api, worker, frontend, checkout, sdk)

### Check API Health

```bash
curl http://localhost:8000/health
```

**Expected:** Returns health status

### Check Job Queue

```bash
curl http://localhost:8000/api/v1/test/jobs/status
```

**Expected:** Returns job statistics

### Verify Database Connection

```bash
docker-compose exec -T postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"
```

**Expected:** Output: `1`

### Verify Redis Connection

```bash
docker-compose exec -T redis redis-cli ping
```

**Expected:** Output: `PONG`

---

## 🧪 API TEST COMMANDS

### 1. Create Order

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

Save the order_id from response, use for next step.

### 2. Create Payment (Async)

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

Save the payment_id from response.

### 3. Check Job Queue (While Processing)

```bash
curl http://localhost:8000/api/v1/test/jobs/status
```

Should show job in "processing" or "completed" state.

### 4. View Payment Status (After 5 seconds)

```bash
sleep 5
curl http://localhost:8000/api/v1/payments/pay_ABC123 \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

Expected: status should be "success"

### 5. Create Refund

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

### 6. List Webhook Logs

```bash
curl http://localhost:8000/api/v1/webhooks?limit=10 \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

Should show webhook delivery logs.

### 7. Retry Failed Webhook (if any)

```bash
curl -X POST http://localhost:8000/api/v1/webhooks/wh_ABC123/retry \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

---

## 📊 MONITORING & DEBUGGING COMMANDS

### View All Service Logs

```bash
docker-compose logs -f
```

### View Specific Service Logs

```bash
docker-compose logs -f api
docker-compose logs -f worker
docker-compose logs -f postgres
docker-compose logs -f redis
```

### Access PostgreSQL Database

```bash
docker-compose exec postgres psql -U gateway_user -d payment_gateway
```

Inside psql:

```sql
-- List all tables
\dt

-- View all orders
SELECT * FROM "Order";

-- View all payments
SELECT * FROM "Payment";

-- View all refunds
SELECT * FROM "Refund";

-- View webhook logs
SELECT * FROM "WebhookLog";

-- Exit
\q
```

### Access Redis Cache

```bash
docker-compose exec redis redis-cli
```

Inside redis-cli:

```redis
-- List all keys
KEYS *

-- Get a specific key
GET keyname

-- Inspect job queue
LLEN celery

-- Exit
QUIT
```

### View Container Stats

```bash
docker stats
```

---

## 🔧 CONTAINER MANAGEMENT COMMANDS

### Stop All Services (Keep Data)

```bash
docker-compose stop
```

### Start Stopped Services

```bash
docker-compose start
```

### Stop and Remove (Keep Data)

```bash
docker-compose down
```

### Stop and Remove Everything (DELETE ALL DATA)

```bash
docker-compose down -v
```

### Restart Specific Service

```bash
docker-compose restart worker
docker-compose restart api
docker-compose restart postgres
```

### View Specific Container Logs

```bash
docker-compose logs api
docker-compose logs worker
docker-compose logs postgres
```

### Execute Command in Container

```bash
docker-compose exec api python -c "print('hello')"
docker-compose exec postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"
```

---

## 🔄 COMMON WORKFLOWS

### Quick Test Workflow

```bash
# 1. Start services
docker-compose up -d && sleep 15

# 2. Verify running
curl http://localhost:8000/health

# 3. Create order
ORDER_ID=$(curl -s -X POST http://localhost:8000/api/v1/orders \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{"amount": 50000, "currency": "INR"}' | grep -o '"id":"[^"]*' | cut -d'"' -f4)

echo "Order ID: $ORDER_ID"

# 4. Create payment
curl -X POST http://localhost:8000/api/v1/payments \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d "{\"order_id\": \"$ORDER_ID\", \"method\": \"upi\", \"vpa\": \"user@paytm\"}"

# 5. Check status
curl http://localhost:8000/api/v1/test/jobs/status
```

### Debug Workflow

```bash
# 1. Check if containers are running
docker-compose ps

# 2. Check logs
docker-compose logs -f worker

# 3. Verify database
docker-compose exec -T postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"

# 4. Verify Redis
docker-compose exec -T redis redis-cli ping

# 5. Test API
curl http://localhost:8000/health
```

### Reset Database Workflow

```bash
# 1. Stop all services
docker-compose down -v

# 2. Start fresh
docker-compose up -d

# 3. Wait
sleep 15

# 4. Verify
curl http://localhost:8000/health
```

---

## 📋 TEST CREDENTIALS

**All API calls use these credentials:**

```
Header: X-Api-Key: key_test_abc123
Header: X-Api-Secret: secret_test_xyz789
Webhook Secret: whsec_test_abc123
Email: test@example.com
```

---

## 🌐 SERVICE URLs

| Service   | Port | URL                        |
| --------- | ---- | -------------------------- |
| API       | 8000 | http://localhost:8000      |
| Dashboard | 3000 | http://localhost:3000      |
| Checkout  | 3001 | http://localhost:3001      |
| SDK       | 3002 | http://localhost:3002      |
| API Docs  | 8000 | http://localhost:8000/docs |
| Database  | 5432 | localhost:5432             |
| Redis     | 6379 | localhost:6379             |

---

## 🆘 TROUBLESHOOTING

### API Not Responding

```bash
# Check if running
docker-compose ps api

# Check logs
docker-compose logs api

# Restart
docker-compose restart api
```

### Worker Not Processing Jobs

```bash
# Check if running
docker-compose ps worker

# Check logs
docker-compose logs -f worker

# Restart
docker-compose restart worker
```

### Database Connection Error

```bash
# Check if running
docker-compose ps postgres

# Test connection
docker-compose exec -T postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"

# Restart
docker-compose restart postgres
```

### Redis Connection Error

```bash
# Test connection
docker-compose exec -T redis redis-cli ping

# Restart
docker-compose restart redis
```

### Port Already in Use

```bash
# Check what's using the port (example: 8000)
netstat -ano | findstr :8000

# Stop that process or use different ports
# Edit docker-compose.yml to change ports
```

---

## ✨ QUICK COMMAND REFERENCE

```bash
# Installation
docker-compose build && docker-compose up -d && sleep 15

# Health Check
curl http://localhost:8000/health

# Status
docker-compose ps

# Logs
docker-compose logs -f

# Stop
docker-compose stop

# Start
docker-compose start

# Full Reset
docker-compose down -v && docker-compose up -d

# Database
docker-compose exec postgres psql -U gateway_user -d payment_gateway

# Redis
docker-compose exec redis redis-cli

# Worker Logs
docker-compose logs -f worker

# API Docs
# Open: http://localhost:8000/docs
```

---

## 📞 SUPPORT

1. Check documentation: [SETUP.md](SETUP.md) and [README.md](README.md)
2. View logs: `docker-compose logs -f <service>`
3. Verify database: `docker-compose exec postgres psql -U gateway_user -d payment_gateway -c "\dt"`
4. Test API: `curl http://localhost:8000/health`
5. Check job queue: `curl http://localhost:8000/api/v1/test/jobs/status`

---

## ✅ IMPLEMENTATION COMPLETE

All Deliverable 2 requirements implemented:

- ✅ 23 API endpoints
- ✅ Async payment processing
- ✅ Webhook system with retry logic
- ✅ Refund management
- ✅ Idempotency support
- ✅ Embeddable SDK
- ✅ Test mode support
- ✅ Complete Docker setup
- ✅ Minimal file count
- ✅ Production-ready code
