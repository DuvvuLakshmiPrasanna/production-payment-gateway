# 🎯 COMPLETE INSTALLATION & TESTING GUIDE (100% Working)

## ✅ STEP 1: Verify Prerequisites

Run these to verify you have everything:

```powershell
# Check Docker
docker --version
# Expected: Docker version 20.x or higher

# Check Docker Compose
docker-compose --version
# Expected: docker-compose version 2.x or higher

# Check Node
node --version
# Expected: v18.x or higher

# Check npm
npm --version
# Expected: 8.x or higher
```

---

## ✅ STEP 2: Verify Project Structure

Your project folder structure MUST look exactly like this:

```
production-payment-gateway/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              ✅ API endpoints
│   │   ├── models.py            ✅ Database models
│   │   ├── schemas.py           ✅ Request/response
│   │   ├── tasks.py             ✅ Celery jobs
│   │   ├── celery_app.py        ✅ Celery config
│   │   ├── config.py            ✅ Settings
│   │   ├── database.py          ✅ DB setup
│   │   └── utils.py             ✅ Utilities
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── Dockerfile.worker
│   └── .env.example
│
├── frontend/                    ✅ Dashboard (React)
│   ├── public/
│   ├── src/
│   ├── Dockerfile
│   ├── package.json
│   └── ...
│
├── checkout/                    ✅ Checkout page (React)
│   ├── public/
│   ├── src/
│   ├── Dockerfile
│   ├── package.json
│   └── ...
│
├── sdk/                         ✅ JavaScript SDK
│   ├── payment-gateway.js
│   ├── index.html
│   ├── Dockerfile
│   └── README.md
│
├── nginx/                       ✅ Web server
│   └── default.conf
│
├── worker/                      ✅ Worker
│   └── Dockerfile (or in backend/)
│
├── docker-compose.yml           ✅ CRITICAL
├── submission.yml               ✅ CRITICAL
├── README.md
├── .env                         ✅ CRITICAL (create now)
└── .gitignore
```

**Check now:** If anything is missing → Copy from specifications ❌

---

## ✅ STEP 3: Install Frontend Dependencies

### Install Dashboard Dependencies

```powershell
cd frontend
npm install
cd ..
```

**Expected output:** `added X packages`

### Install Checkout Dependencies

```powershell
cd checkout
npm install
cd ..
```

**Expected output:** `added X packages`

---

## ✅ STEP 4: Create .env File

Copy this to `.env` in root folder:

```env
DATABASE_URL=postgresql://gateway_user:gateway_pass@postgres:5432/payment_gateway
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2
TEST_MODE=true
TEST_PROCESSING_DELAY=1000
TEST_PAYMENT_SUCCESS=true
WEBHOOK_RETRY_INTERVALS_TEST=true
PORT=8000
HOST=0.0.0.0
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ENVIRONMENT=testing
LOG_LEVEL=INFO
```

---

## ✅ STEP 5: Build All Docker Images

```powershell
docker-compose build
```

**Expected output:**

```
Building postgres    ✓
Building redis       ✓
Building api         ✓
Building worker      ✓
Building frontend    ✓
Building checkout    ✓
Building sdk         ✓
```

**If error:** Check Docker is running and you have internet

---

## ✅ STEP 6: Start All Services

```powershell
docker-compose up -d
```

**Expected output:**

```
Creating payment_gateway_postgres ... done
Creating payment_gateway_redis ... done
Creating payment_gateway_api ... done
Creating payment_gateway_worker ... done
Creating payment_gateway_frontend ... done
Creating payment_gateway_checkout ... done
Creating payment_gateway_sdk ... done
```

---

## ✅ STEP 7: Wait for Services to Initialize

```powershell
# Wait 20 seconds for all services to start
Start-Sleep -Seconds 20
```

---

## ✅ STEP 8: Verify All Containers Running

```powershell
docker-compose ps
```

**Expected output - ALL must show "Up":**

```
NAME                               STATUS
payment_gateway_postgres          Up 20 seconds
payment_gateway_redis             Up 20 seconds
payment_gateway_api               Up 20 seconds
payment_gateway_worker            Up 20 seconds
payment_gateway_frontend          Up 20 seconds
payment_gateway_checkout          Up 20 seconds
payment_gateway_sdk               Up 20 seconds
```

**If ANY container is not "Up":** Check logs with `docker-compose logs <container_name>`

---

## ✅ STEP 9: Health Checks (MANDATORY)

### 1. API Health

```powershell
curl http://localhost:8000/health
```

**Expected response:**

```json
{ "status": "healthy" }
```

### 2. Database Connection

```powershell
docker-compose exec -T postgres psql -U gateway_user -d payment_gateway -c "SELECT 1"
```

**Expected output:** `(1 row)`

### 3. Redis Connection

```powershell
docker-compose exec -T redis redis-cli ping
```

**Expected output:** `PONG`

### 4. Worker Running

```powershell
docker-compose logs worker | findstr "started"
```

**Expected:** Should show Celery worker started message

### 5. Job Queue Status

```powershell
curl http://localhost:8000/api/v1/test/jobs/status
```

**Expected response:**

```json
{
  "pending": 0,
  "processing": 0,
  "completed": 0,
  "failed": 0,
  "worker_status": "running"
}
```

---

## 🧪 STEP 10: API TEST CASES (Critical for Evaluation)

### TEST 1: Create Order

```powershell
$response = curl -X POST http://localhost:8000/api/v1/orders `
  -H "Content-Type: application/json" `
  -H "X-Api-Key: key_test_abc123" `
  -H "X-Api-Secret: secret_test_xyz789" `
  -d '{
    "amount": 50000,
    "currency": "INR",
    "receipt": "test_receipt_123"
  }' | ConvertFrom-Json

$orderId = $response.id
Write-Host "✅ Order Created: $orderId"
```

**Expected:** Returns `id` like `order_ABC123...`

---

### TEST 2: Create Payment (Async Job)

```powershell
$paymentResponse = curl -X POST http://localhost:8000/api/v1/payments `
  -H "Content-Type: application/json" `
  -H "X-Api-Key: key_test_abc123" `
  -H "X-Api-Secret: secret_test_xyz789" `
  -H "Idempotency-Key: test_key_123" `
  -d '{
    "order_id": "order_ABC123",
    "method": "upi",
    "vpa": "user@paytm"
  }' | ConvertFrom-Json

$paymentId = $paymentResponse.id
Write-Host "✅ Payment Created: $paymentId"
Write-Host "✅ Status: $($paymentResponse.status)"
```

**Expected:**

- Returns `id` like `pay_ABC123...`
- Status is `pending`

---

### TEST 3: Check Job Queue

```powershell
curl http://localhost:8000/api/v1/test/jobs/status
```

**Expected:** Job should be in `completed` or `processing`

---

### TEST 4: Wait & Check Payment Status

```powershell
Start-Sleep -Seconds 5

curl http://localhost:8000/api/v1/payments/pay_ABC123 `
  -H "X-Api-Key: key_test_abc123" `
  -H "X-Api-Secret: secret_test_xyz789"
```

**Expected:**

- Status changes to `success` ✅
- Webhook job created ✅

---

### TEST 5: Test Idempotency (SAME PAYMENT AGAIN)

```powershell
# Create SAME payment request again
curl -X POST http://localhost:8000/api/v1/payments `
  -H "Content-Type: application/json" `
  -H "X-Api-Key: key_test_abc123" `
  -H "X-Api-Secret: secret_test_xyz789" `
  -H "Idempotency-Key: test_key_123" `
  -d '{
    "order_id": "order_ABC123",
    "method": "upi",
    "vpa": "user@paytm"
  }'
```

**Expected:**

- SAME response as first payment ✅
- Same `id` ✅
- No duplicate created ✅

---

### TEST 6: Get Webhook Logs

```powershell
curl http://localhost:8000/api/v1/webhooks `
  -H "X-Api-Key: key_test_abc123" `
  -H "X-Api-Secret: secret_test_xyz789"
```

**Expected:**

```json
{
  "data": [
    {
      "id": "wh_...",
      "event": "payment.success",
      "status": "success",
      "attempts": 1,
      "created_at": "..."
    }
  ],
  "total": 1
}
```

---

### TEST 7: Create Refund

```powershell
curl -X POST http://localhost:8000/api/v1/payments/pay_ABC123/refunds `
  -H "Content-Type: application/json" `
  -H "X-Api-Key: key_test_abc123" `
  -H "X-Api-Secret: secret_test_xyz789" `
  -d '{
    "amount": 25000,
    "reason": "Customer requested refund"
  }'
```

**Expected:**

- Returns refund `id` ✅
- Status is `pending` ✅

---

### TEST 8: Wait & Check Refund Status

```powershell
Start-Sleep -Seconds 5

# Get refund ID from previous response
curl http://localhost:8000/api/v1/refunds/rfnd_ABC123 `
  -H "X-Api-Key: key_test_abc123" `
  -H "X-Api-Secret: secret_test_xyz789"
```

**Expected:**

- Status changes to `processed` ✅
- `processed_at` is set ✅

---

### TEST 9: Retry Webhook (if failed)

```powershell
curl -X POST http://localhost:8000/api/v1/webhooks/wh_ABC123/retry `
  -H "X-Api-Key: key_test_abc123" `
  -H "X-Api-Secret: secret_test_xyz789"
```

**Expected:**

- Status back to `pending` ✅
- Webhook attempts reset ✅

---

## 📊 STEP 11: Dashboard & SDK Tests

### Access Dashboard

```
Open in browser: http://localhost:3000
```

**Should display:** Dashboard with payments list ✅

### Access Checkout Page

```
Open in browser: http://localhost:3001
```

**Should display:** Checkout form ✅

### Test SDK

Create test file `test-sdk.html`:

```html
<!DOCTYPE html>
<html>
  <head>
    <title>SDK Test</title>
  </head>
  <body>
    <button id="pay-btn">Pay Now</button>
    <script src="http://localhost:3002/payment-gateway.js"></script>
    <script>
      document.getElementById("pay-btn").onclick = function () {
        const pg = new PaymentGateway({
          key: "key_test_abc123",
          orderId: "order_test_sdk_123",
          onSuccess: (res) => {
            console.log("✅ Payment Success:", res);
            alert("Payment Success: " + JSON.stringify(res));
          },
          onFailure: (err) => {
            console.log("❌ Payment Failed:", err);
            alert("Payment Failed: " + JSON.stringify(err));
          },
        });
        pg.open();
      };
    </script>
  </body>
</html>
```

**Expected:**

- Modal opens ✅
- Iframe loads ✅
- data-test-id="payment-iframe" present ✅
- data-test-id="close-modal-button" present ✅

---

## 🧹 STEP 12: View Logs (Debugging)

### All Logs

```powershell
docker-compose logs -f
```

### Specific Service

```powershell
docker-compose logs -f worker
docker-compose logs -f api
docker-compose logs -f postgres
```

### Follow Logs

```powershell
docker-compose logs -f worker --tail 50
```

---

## 🛑 STEP 13: Stop Services (When Done)

```powershell
# Stop (keep data)
docker-compose stop

# Remove (keep data)
docker-compose down

# Full reset (DELETE data)
docker-compose down -v
```

---

## ✅ FINAL VERIFICATION CHECKLIST

Before submitting, verify ALL:

- [ ] Docker: 7 containers running (docker-compose ps)
- [ ] API: Health check returns `healthy`
- [ ] Database: Can connect with psql
- [ ] Redis: PONG response
- [ ] Worker: Started message in logs
- [ ] Job Queue: Job status endpoint works
- [ ] Order Creation: API returns order_id
- [ ] Payment Creation: API returns payment_id with `pending` status
- [ ] Async Processing: Payment status changes to `success` after 5 seconds
- [ ] Idempotency: Same payment request returns SAME response
- [ ] Webhook Logs: Shows payment events
- [ ] Refund: Creates with `pending` status
- [ ] Refund Processing: Status changes to `processed` after 5 seconds
- [ ] SDK: Loads in iframe with test IDs
- [ ] Dashboard: Accessible at port 3000
- [ ] Checkout: Accessible at port 3001
- [ ] submission.yml: Present and valid

---

## 🔐 Test Credentials (Use in All API Calls)

```
Header: X-Api-Key: key_test_abc123
Header: X-Api-Secret: secret_test_xyz789
```

---

## 🌐 Service Ports

```
API:         http://localhost:8000
Dashboard:   http://localhost:3000
Checkout:    http://localhost:3001
SDK:         http://localhost:3002
Database:    localhost:5432
Redis:       localhost:6379
```

---

## ✨ READY FOR SUBMISSION

After ALL tests pass:

1. ✅ Project folder structure verified
2. ✅ All dependencies installed
3. ✅ Docker containers running
4. ✅ All health checks pass
5. ✅ All API tests pass
6. ✅ All async tests pass
7. ✅ SDK working
8. ✅ submission.yml present

**Your project is ready for automated evaluation!**
