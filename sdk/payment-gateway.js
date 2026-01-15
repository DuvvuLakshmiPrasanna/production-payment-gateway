/**
 * Payment Gateway SDK - Embeddable JavaScript SDK
 * Allows merchants to embed a payment form on their websites
 */

class PaymentGateway {
  constructor(options) {
    // Validate required options
    if (!options.key) {
      throw new Error('API key is required');
    }
    if (!options.orderId) {
      throw new Error('Order ID is required');
    }

    this.options = {
      key: options.key,
      orderId: options.orderId,
      onSuccess: options.onSuccess || (() => {}),
      onFailure: options.onFailure || (() => {}),
      onClose: options.onClose || (() => {})
    };

    this.modal = null;
    this.iframe = null;
  }

  open() {
    // Create modal overlay
    const modalOverlay = document.createElement('div');
    modalOverlay.className = 'modal-overlay';
    modalOverlay.style.cssText = `
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      background-color: rgba(0, 0, 0, 0.5);
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 9999;
    `;

    // Create modal container
    const modalContainer = document.createElement('div');
    modalContainer.id = 'payment-gateway-modal';
    modalContainer.setAttribute('data-test-id', 'payment-modal');
    modalContainer.className = 'modal-content';
    modalContainer.style.cssText = `
      position: relative;
      width: 100%;
      max-width: 500px;
      height: 600px;
      background-color: white;
      border-radius: 8px;
      box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
      overflow: hidden;
    `;

    // Create close button
    const closeButton = document.createElement('button');
    closeButton.className = 'close-button';
    closeButton.setAttribute('data-test-id', 'close-modal-button');
    closeButton.textContent = '×';
    closeButton.style.cssText = `
      position: absolute;
      top: 10px;
      right: 10px;
      background: none;
      border: none;
      font-size: 28px;
      cursor: pointer;
      color: #666;
      z-index: 10000;
      padding: 0;
      width: 30px;
      height: 30px;
      display: flex;
      align-items: center;
      justify-content: center;
    `;
    closeButton.onclick = () => this.close();

    // Create iframe
    const checkoutUrl = `http://localhost:3001/checkout?order_id=${this.options.orderId}&embedded=true&key=${this.options.key}`;

    this.iframe = document.createElement('iframe');
    this.iframe.setAttribute('data-test-id', 'payment-iframe');
    this.iframe.src = checkoutUrl;
    this.iframe.style.cssText = `
      width: 100%;
      height: 100%;
      border: none;
      border-radius: 8px;
    `;
    this.iframe.allow = 'payment';

    // Append elements
    modalContainer.appendChild(this.iframe);
    modalContainer.appendChild(closeButton);
    modalOverlay.appendChild(modalContainer);
    document.body.appendChild(modalOverlay);

    this.modal = modalOverlay;

    // Set up message listener for cross-origin communication
    window.addEventListener('message', (event) => this.handleMessage(event));

    // Close on background click
    modalOverlay.addEventListener('click', (e) => {
      if (e.target === modalOverlay) {
        this.close();
      }
    });
  }

  close() {
    if (this.modal) {
      this.modal.remove();
      this.modal = null;
      this.iframe = null;
    }
    this.options.onClose();
  }

  handleMessage(event) {
    // Accept messages from iframe
    if (!this.iframe) return;

    const data = event.data;

    if (!data || !data.type) return;

    switch (data.type) {
      case 'payment_success':
        this.options.onSuccess({
          paymentId: data.data?.paymentId,
          orderId: data.data?.orderId,
          status: 'success'
        });
        this.close();
        break;

      case 'payment_failed':
        this.options.onFailure({
          error: data.data?.error || 'Payment failed',
          orderId: data.data?.orderId
        });
        break;

      case 'close_modal':
        this.close();
        break;

      default:
        break;
    }
  }

  // Send message to iframe
  sendMessage(type, data) {
    if (this.iframe && this.iframe.contentWindow) {
      this.iframe.contentWindow.postMessage(
        {
          type,
          data
        },
        '*'
      );
    }
  }
}

// Expose globally
if (typeof window !== 'undefined') {
  window.PaymentGateway = PaymentGateway;
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
  module.exports = PaymentGateway;
}
