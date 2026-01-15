# ⚡ QUICK START - COPY & PASTE COMMANDS

## 🚀 Installation (1 Step)

```bash
cd production-payment-gateway && docker-compose build && docker-compose up -d && sleep 15
```

## ✅ Verify (Copy Each Line)

```bash
# Check all containers running
docker-compose ps

# Check API is healthy
curl http://localhost:8000/health

# Check job queue
curl http://localhost:8000/api/v1/test/jobs/status

# Check database connection
docker-compose exec -T postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"

# Check Redis connection
docker-compose exec -T redis redis-cli ping
```

---

## 🧪 Test Payment Flow (Copy Each Step)

### Step 1: Create Order

```bash
curl -X POST http://localhost:8000/api/v1/orders \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{
    "amount": 50000,
    "currency": "INR",
    "receipt": "test_123"
  }'
```

**Save:** Copy the `order_id` from response (e.g., `order_ABC123`)

### Step 2: Create Payment (Async Job)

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

**Save:** Copy the `id` from response (e.g., `pay_ABC123`)

### Step 3: Check Job Processing (Immediate)

```bash
curl http://localhost:8000/api/v1/test/jobs/status
```

**Expected:** Job in "completed" or "processing" state

### Step 4: Check Payment Status (After 3-5 Seconds)

```bash
sleep 5
curl http://localhost:8000/api/v1/payments/pay_ABC123 \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

**Expected:** `"status": "success"`

### Step 5: Create Refund

```bash
curl -X POST http://localhost:8000/api/v1/payments/pay_ABC123/refunds \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789" \
  -d '{
    "amount": 25000,
    "reason": "Test refund"
  }'
```

### Step 6: List Webhook Logs

```bash
curl http://localhost:8000/api/v1/webhooks \
  -H "X-Api-Key: key_test_abc123" \
  -H "X-Api-Secret: secret_test_xyz789"
```

**Expected:** Webhook delivery logs showing payment events

---

## 📊 Monitoring

### View All Logs

```bash
docker-compose logs -f
```

### View Worker Logs (To See Job Processing)

```bash
docker-compose logs -f worker
```

### View API Logs

```bash
docker-compose logs -f api
```

### View Database

```bash
docker-compose exec postgres psql -U gateway_user -d payment_gateway
```

Inside psql:

```sql
SELECT * FROM "Payment";
\q
```

---

## 🛑 Stop & Cleanup

### Stop Services (Keep Data)

```bash
docker-compose stop
```

### Stop & Remove (Keep Data)

```bash
docker-compose down
```

### Full Reset (DELETE ALL DATA)

```bash
docker-compose down -v
docker-compose up -d
sleep 15
```

---

## 🔑 Credentials

Use for all API calls:

```
X-Api-Key: key_test_abc123
X-Api-Secret: secret_test_xyz789
```

---

## 🌐 Access Services

- **API:** http://localhost:8000
- **Dashboard:** http://localhost:3000
- **Checkout:** http://localhost:3001
- **SDK:** http://localhost:3002
- **API Docs:** http://localhost:8000/docs

---

## 📖 Full Documentation

- **Installation Guide:** [SETUP.md](SETUP.md)
- **All Commands:** [COMMANDS_REFERENCE.md](COMMANDS_REFERENCE.md)
- **Overview:** [README.md](README.md)

---

## ✅ Success Checklist

- [ ] All 7 containers running: `docker-compose ps`
- [ ] API health check passes: `curl http://localhost:8000/health`
- [ ] Job queue working: `curl http://localhost:8000/api/v1/test/jobs/status`
- [ ] Created test order
- [ ] Created test payment
- [ ] Payment status is "success" after 5 seconds
- [ ] Created test refund
- [ ] Webhook logs showing events

**If all checkboxes passed → Ready for submission!**
