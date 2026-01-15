import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import './App.css';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [payments, setPayments] = useState([]);
  const [stats, setStats] = useState({
    totalPayments: 0,
    totalAmount: 0,
    completedPayments: 0,
    pendingPayments: 0
  });
  const [webhookLogs, setWebhookLogs] = useState([]);
  const [webhookUrl, setWebhookUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchPayments();
    fetchWebhookLogs();
  }, []);

  const fetchPayments = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_URL}/payments?limit=100`);
      setPayments(response.data);
      
      // Calculate stats
      const total = response.data.length;
      const amount = response.data.reduce((sum, p) => sum + p.amount, 0);
      const completed = response.data.filter(p => p.status === 'completed').length;
      const pending = response.data.filter(p => p.status === 'pending').length;
      
      setStats({
        totalPayments: total,
        totalAmount: amount,
        completedPayments: completed,
        pendingPayments: pending
      });
    } catch (err) {
      setError('Failed to fetch payments');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchWebhookLogs = async () => {
    try {
      const response = await axios.get(`${API_URL}/payments`);
      const allLogs = [];
      for (const payment of response.data) {
        const logs = await axios.get(`${API_URL}/payments/${payment.id}/webhooks`);
        allLogs.push(...logs.data);
      }
      setWebhookLogs(allLogs);
    } catch (err) {
      console.error('Failed to fetch webhook logs', err);
    }
  };

  const configureWebhook = async () => {
    if (!webhookUrl) {
      setError('Please enter a webhook URL');
      return;
    }
    try {
      await axios.post(`${API_URL}/webhooks/configure`, {
        webhook_url: webhookUrl,
        event_types: ['payment.completed', 'payment.failed', 'refund.completed']
      });
      setError('');
      alert('Webhook configured successfully');
      setWebhookUrl('');
    } catch (err) {
      setError('Failed to configure webhook');
    }
  };

  const statusColors = {
    'completed': '#10b981',
    'pending': '#f59e0b',
    'processing': '#3b82f6',
    'failed': '#ef4444'
  };

  const getStatusColor = (status) => statusColors[status] || '#6b7280';

  const dashboardData = [
    { name: 'Jan', amount: 4000, payments: 10 },
    { name: 'Feb', amount: 3000, payments: 8 },
    { name: 'Mar', amount: 5000, payments: 12 },
    { name: 'Apr', amount: 4500, payments: 11 },
    { name: 'May', amount: 6000, payments: 15 }
  ];

  const webhookStatusData = [
    { name: 'Delivered', value: webhookLogs.filter(w => w.status === 'delivered').length, color: '#10b981' },
    { name: 'Failed', value: webhookLogs.filter(w => w.status === 'failed').length, color: '#ef4444' },
    { name: 'Pending', value: webhookLogs.filter(w => w.status === 'pending').length, color: '#f59e0b' }
  ];

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <h1 data-test-id="dashboard-title">Payment Gateway Dashboard</h1>
          <div className="header-actions">
            <button onClick={fetchPayments} className="btn btn-secondary">Refresh</button>
          </div>
        </div>
      </header>

      <div className="sidebar">
        <nav className="nav">
          <button 
            className={`nav-item ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
            data-test-id="nav-dashboard"
          >
            Dashboard
          </button>
          <button 
            className={`nav-item ${activeTab === 'payments' ? 'active' : ''}`}
            onClick={() => setActiveTab('payments')}
            data-test-id="nav-payments"
          >
            Payments
          </button>
          <button 
            className={`nav-item ${activeTab === 'webhooks' ? 'active' : ''}`}
            onClick={() => setActiveTab('webhooks')}
            data-test-id="nav-webhooks"
          >
            Webhooks
          </button>
          <button 
            className={`nav-item ${activeTab === 'logs' ? 'active' : ''}`}
            onClick={() => setActiveTab('logs')}
            data-test-id="nav-logs"
          >
            Logs
          </button>
        </nav>
      </div>

      <main className="main-content">
        {error && <div className="error-message" data-test-id="error-message">{error}</div>}
        
        {activeTab === 'dashboard' && (
          <div className="dashboard" data-test-id="dashboard-view">
            <div className="stats-grid">
              <div className="stat-card" data-test-id="stat-total-payments">
                <h3>Total Payments</h3>
                <p className="stat-value">{stats.totalPayments}</p>
              </div>
              <div className="stat-card" data-test-id="stat-total-amount">
                <h3>Total Amount</h3>
                <p className="stat-value">${stats.totalAmount.toFixed(2)}</p>
              </div>
              <div className="stat-card" data-test-id="stat-completed">
                <h3>Completed</h3>
                <p className="stat-value">{stats.completedPayments}</p>
              </div>
              <div className="stat-card" data-test-id="stat-pending">
                <h3>Pending</h3>
                <p className="stat-value">{stats.pendingPayments}</p>
              </div>
            </div>

            <div className="charts-grid">
              <div className="chart-container" data-test-id="chart-revenue">
                <h3>Revenue Trend</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={dashboardData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="amount" stroke="#3b82f6" />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              <div className="chart-container" data-test-id="chart-payments">
                <h3>Payments Count</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={dashboardData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="payments" fill="#10b981" />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="chart-container" data-test-id="chart-webhook-status">
                <h3>Webhook Status Distribution</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie data={webhookStatusData} cx="50%" cy="50%" labelLine={false} label={({ name, value }) => `${name}: ${value}`} outerRadius={80} fill="#8884d8" dataKey="value">
                      {webhookStatusData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'payments' && (
          <div className="payments-view" data-test-id="payments-view">
            <h2>All Payments</h2>
            {loading ? (
              <p>Loading...</p>
            ) : (
              <div className="table-container">
                <table className="data-table" data-test-id="payments-table">
                  <thead>
                    <tr>
                      <th>Payment ID</th>
                      <th>Customer ID</th>
                      <th>Amount</th>
                      <th>Currency</th>
                      <th>Status</th>
                      <th>Created At</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {payments.map((payment) => (
                      <tr key={payment.id} data-test-id={`payment-row-${payment.id}`}>
                        <td className="payment-id">{payment.id}</td>
                        <td>{payment.customer_id}</td>
                        <td>${payment.amount.toFixed(2)}</td>
                        <td>{payment.currency}</td>
                        <td>
                          <span className="status-badge" style={{ backgroundColor: getStatusColor(payment.status) }}>
                            {payment.status}
                          </span>
                        </td>
                        <td>{new Date(payment.created_at).toLocaleString()}</td>
                        <td>
                          <button className="btn btn-small" data-test-id={`view-btn-${payment.id}`}>View</button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {activeTab === 'webhooks' && (
          <div className="webhooks-view" data-test-id="webhooks-view">
            <h2>Webhook Configuration</h2>
            <div className="webhook-config" data-test-id="webhook-config">
              <label>Webhook URL</label>
              <input 
                type="url" 
                value={webhookUrl}
                onChange={(e) => setWebhookUrl(e.target.value)}
                placeholder="https://your-server.com/webhooks"
                data-test-id="webhook-url-input"
              />
              <button onClick={configureWebhook} className="btn btn-primary" data-test-id="configure-webhook-btn">
                Configure Webhook
              </button>
            </div>
          </div>
        )}

        {activeTab === 'logs' && (
          <div className="logs-view" data-test-id="logs-view">
            <h2>Webhook Logs</h2>
            <div className="table-container">
              <table className="data-table" data-test-id="webhook-logs-table">
                <thead>
                  <tr>
                    <th>Log ID</th>
                    <th>Payment ID</th>
                    <th>Event Type</th>
                    <th>Status</th>
                    <th>Attempts</th>
                    <th>Created At</th>
                  </tr>
                </thead>
                <tbody>
                  {webhookLogs.map((log) => (
                    <tr key={log.id} data-test-id={`webhook-log-${log.id}`}>
                      <td>{log.id}</td>
                      <td>{log.payment_id}</td>
                      <td>{log.event_type}</td>
                      <td>
                        <span className="status-badge" style={{ backgroundColor: getStatusColor(log.status) }}>
                          {log.status}
                        </span>
                      </td>
                      <td>{log.attempts}/{log.max_attempts}</td>
                      <td>{new Date(log.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
