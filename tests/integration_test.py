import requests
import json
import time
from datetime import datetime
import hmac
import hashlib

BASE_URL = "http://localhost:8000"

class TestPaymentGateway:
    
    @staticmethod
    def log(message):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
    
    @staticmethod
    def test_health_check():
        """Test API health check"""
        TestPaymentGateway.log("Testing health check...")
        response = requests.get(f"{BASE_URL}/health")
        assert response.status_code == 200, f"Health check failed: {response.status_code}"
        data = response.json()
        assert data["status"] == "healthy", "API is not healthy"
        TestPaymentGateway.log("✓ Health check passed")
        return True
    
    @staticmethod
    def test_create_payment():
        """Test payment creation"""
        TestPaymentGateway.log("Testing payment creation...")
        
        payload = {
            "customer_id": "test_cust_001",
            "amount": 99.99,
            "currency": "USD",
            "payment_method": "card",
            "description": "Test payment",
            "metadata": {
                "order_id": "ORD-123",
                "test": True
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/payments",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 200, f"Payment creation failed: {response.text}"
        data = response.json()
        assert data["id"], "Payment ID not returned"
        assert data["status"] in ["pending", "processing"], f"Invalid status: {data['status']}"
        
        TestPaymentGateway.log(f"✓ Payment created: {data['id']}")
        return data
    
    @staticmethod
    def test_get_payment(payment_id):
        """Test getting payment details"""
        TestPaymentGateway.log(f"Testing get payment {payment_id}...")
        
        response = requests.get(f"{BASE_URL}/payments/{payment_id}")
        assert response.status_code == 200, f"Failed to get payment: {response.status_code}"
        
        data = response.json()
        assert data["id"] == payment_id, "Payment ID mismatch"
        
        TestPaymentGateway.log("✓ Payment retrieved successfully")
        return data
    
    @staticmethod
    def test_list_payments():
        """Test listing payments"""
        TestPaymentGateway.log("Testing list payments...")
        
        response = requests.get(f"{BASE_URL}/payments?limit=10")
        assert response.status_code == 200, "Failed to list payments"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        
        TestPaymentGateway.log(f"✓ Listed {len(data)} payments")
        return data
    
    @staticmethod
    def test_create_refund(payment_id):
        """Test refund creation"""
        TestPaymentGateway.log(f"Testing refund creation for {payment_id}...")
        
        payload = {
            "amount": 25.00,
            "reason": "Customer request - testing"
        }
        
        response = requests.post(
            f"{BASE_URL}/payments/{payment_id}/refunds",
            json=payload
        )
        
        assert response.status_code == 200, f"Refund creation failed: {response.text}"
        data = response.json()
        assert data["id"], "Refund ID not returned"
        assert data["status"] in ["pending", "processing"], f"Invalid status: {data['status']}"
        
        TestPaymentGateway.log(f"✓ Refund created: {data['id']}")
        return data
    
    @staticmethod
    def test_webhook_logs(payment_id):
        """Test getting webhook logs"""
        TestPaymentGateway.log(f"Testing webhook logs for {payment_id}...")
        
        response = requests.get(f"{BASE_URL}/payments/{payment_id}/webhooks")
        assert response.status_code == 200, "Failed to get webhook logs"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        
        TestPaymentGateway.log(f"✓ Retrieved {len(data)} webhook logs")
        return data
    
    @staticmethod
    def test_job_status():
        """Test job queue status"""
        TestPaymentGateway.log("Testing job status...")
        
        response = requests.get(f"{BASE_URL}/jobs/status")
        assert response.status_code == 200, "Failed to get job status"
        
        data = response.json()
        assert "status" in data, "Status field missing"
        
        TestPaymentGateway.log(f"✓ Job status: {data['status']} (pending: {data.get('pending', 0)})")
        return data
    
    @staticmethod
    def test_idempotency():
        """Test idempotency key handling"""
        TestPaymentGateway.log("Testing idempotency...")
        
        idempotency_key = "test_idem_" + str(int(time.time()))
        payload = {
            "customer_id": "test_cust_002",
            "amount": 150.00,
            "currency": "USD",
            "payment_method": "card"
        }
        
        # First request
        response1 = requests.post(
            f"{BASE_URL}/payments",
            json=payload,
            headers={
                "X-Idempotency-Key": idempotency_key,
                "Content-Type": "application/json"
            }
        )
        
        assert response1.status_code == 200, "First request failed"
        data1 = response1.json()
        payment_id1 = data1["id"]
        
        # Second request with same key
        time.sleep(1)
        response2 = requests.post(
            f"{BASE_URL}/payments",
            json=payload,
            headers={
                "X-Idempotency-Key": idempotency_key,
                "Content-Type": "application/json"
            }
        )
        
        assert response2.status_code == 200, "Second request failed"
        data2 = response2.json()
        payment_id2 = data2["id"]
        
        assert payment_id1 == payment_id2, "Idempotency key not working - different payment IDs"
        
        TestPaymentGateway.log(f"✓ Idempotency working correctly")
        return data1
    
    @staticmethod
    def run_all_tests():
        """Run all tests"""
        print("\n" + "="*60)
        print("Payment Gateway Integration Tests")
        print("="*60 + "\n")
        
        try:
            # Basic tests
            TestPaymentGateway.test_health_check()
            
            # Payment tests
            payment = TestPaymentGateway.test_create_payment()
            time.sleep(2)  # Wait for async processing
            
            TestPaymentGateway.test_get_payment(payment["id"])
            TestPaymentGateway.test_list_payments()
            
            # Refund tests
            refund = TestPaymentGateway.test_create_refund(payment["id"])
            time.sleep(2)  # Wait for async processing
            
            # Webhook tests
            TestPaymentGateway.test_webhook_logs(payment["id"])
            
            # Job queue tests
            TestPaymentGateway.test_job_status()
            
            # Idempotency tests
            TestPaymentGateway.test_idempotency()
            
            print("\n" + "="*60)
            print("✓ ALL TESTS PASSED!")
            print("="*60 + "\n")
            
            return True
            
        except AssertionError as e:
            print(f"\n❌ Test failed: {e}\n")
            return False
        except Exception as e:
            print(f"\n❌ Error: {e}\n")
            return False

if __name__ == "__main__":
    import sys
    success = TestPaymentGateway.run_all_tests()
    sys.exit(0 if success else 1)
