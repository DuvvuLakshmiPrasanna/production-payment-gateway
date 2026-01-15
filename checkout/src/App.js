import React, { useState } from 'react';
import axios from 'axios';
import './App.css';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [formData, setFormData] = useState({
    customerId: '',
    amount: '',
    currency: 'USD',
    paymentMethod: 'card',
    description: '',
    email: ''
  });
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const generateIdempotencyKey = () => {
    return `checkout_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    setIsProcessing(true);

    try {
      const idempotencyKey = generateIdempotencyKey();
      
      const response = await axios.post(`${API_URL}/payments`, {
        customer_id: formData.customerId,
        amount: parseFloat(formData.amount),
        currency: formData.currency,
        payment_method: formData.paymentMethod,
        description: formData.description,
        idempotency_key: idempotencyKey,
        metadata: {
          email: formData.email,
          checkout_time: new Date().toISOString()
        }
      }, {
        headers: {
          'X-Idempotency-Key': idempotencyKey
        }
      });

      setResult({
        success: true,
        paymentId: response.data.id,
        status: response.data.status,
        amount: response.data.amount,
        currency: response.data.currency
      });

      setFormData({
        customerId: '',
        amount: '',
        currency: 'USD',
        paymentMethod: 'card',
        description: '',
        email: ''
      });

    } catch (err) {
      setError(err.response?.data?.detail || 'Payment processing failed. Please try again.');
      console.error('Payment error:', err);
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="checkout-app">
      <header className="checkout-header">
        <h1>Payment Checkout</h1>
        <p>Secure Payment Gateway</p>
      </header>

      <main className="checkout-main">
        <div className="checkout-container">
          <div className="payment-form-section">
            <h2>Enter Payment Details</h2>

            {error && (
              <div className="alert alert-error" data-test-id="error-alert">
                {error}
              </div>
            )}

            {result && (
              <div className="alert alert-success" data-test-id="success-alert">
                <h3>Payment Processed Successfully!</h3>
                <p><strong>Payment ID:</strong> {result.paymentId}</p>
                <p><strong>Amount:</strong> {result.currency} {result.amount}</p>
                <p><strong>Status:</strong> {result.status}</p>
                <p className="payment-info">Your payment is being processed asynchronously. You will receive a webhook notification once complete.</p>
              </div>
            )}

            <form onSubmit={handleSubmit} data-test-id="checkout-form">
              <div className="form-group">
                <label htmlFor="customerId">Customer ID *</label>
                <input
                  id="customerId"
                  type="text"
                  name="customerId"
                  value={formData.customerId}
                  onChange={handleChange}
                  placeholder="cust_123456"
                  required
                  data-test-id="customer-id-input"
                />
              </div>

              <div className="form-group">
                <label htmlFor="email">Email Address *</label>
                <input
                  id="email"
                  type="email"
                  name="email"
                  value={formData.email}
                  onChange={handleChange}
                  placeholder="customer@example.com"
                  required
                  data-test-id="email-input"
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="amount">Amount *</label>
                  <input
                    id="amount"
                    type="number"
                    name="amount"
                    value={formData.amount}
                    onChange={handleChange}
                    placeholder="99.99"
                    step="0.01"
                    min="0"
                    required
                    data-test-id="amount-input"
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="currency">Currency</label>
                  <select
                    id="currency"
                    name="currency"
                    value={formData.currency}
                    onChange={handleChange}
                    data-test-id="currency-select"
                  >
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="GBP">GBP</option>
                    <option value="INR">INR</option>
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="paymentMethod">Payment Method *</label>
                <select
                  id="paymentMethod"
                  name="paymentMethod"
                  value={formData.paymentMethod}
                  onChange={handleChange}
                  data-test-id="payment-method-select"
                >
                  <option value="card">Credit/Debit Card</option>
                  <option value="bank_transfer">Bank Transfer</option>
                  <option value="wallet">Digital Wallet</option>
                  <option value="upi">UPI</option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="description">Description</label>
                <textarea
                  id="description"
                  name="description"
                  value={formData.description}
                  onChange={handleChange}
                  placeholder="Order description (optional)"
                  rows="3"
                  data-test-id="description-input"
                />
              </div>

              <button
                type="submit"
                disabled={isProcessing}
                className="btn-submit"
                data-test-id="submit-payment-btn"
              >
                {isProcessing ? 'Processing...' : 'Complete Payment'}
              </button>
            </form>
          </div>

          <div className="payment-summary-section">
            <h3>Payment Summary</h3>
            <div className="summary-item">
              <span>Amount:</span>
              <span className="summary-value">{formData.currency} {formData.amount || '0.00'}</span>
            </div>
            <div className="summary-item">
              <span>Payment Method:</span>
              <span className="summary-value">{formData.paymentMethod}</span>
            </div>
            <div className="summary-item">
              <span>Customer ID:</span>
              <span className="summary-value" data-test-id="summary-customer-id">{formData.customerId || 'Not entered'}</span>
            </div>

            <div className="security-info">
              <h4>Security Features</h4>
              <ul>
                <li>🔐 HMAC Signature Verification</li>
                <li>🔑 Idempotency Key Handling</li>
                <li>🔄 Webhook Delivery Tracking</li>
                <li>📊 Async Payment Processing</li>
                <li>♻️ Automatic Retry Logic</li>
              </ul>
            </div>
          </div>
        </div>
      </main>

      <footer className="checkout-footer">
        <p>&copy; 2025 Payment Gateway. All rights reserved.</p>
      </footer>
    </div>
  );
}

export default App;
