# Payment Gateway Embeddable SDK

Integrate secure payment processing into your website with a few lines of code.

## Features

- 🔒 Secure HMAC signature verification
- 🔑 Built-in idempotency key handling
- ⚡ Async payment processing
- 🔄 Webhook delivery tracking
- 📱 Fully responsive design
- 🎨 Customizable styling
- 🌍 Multiple currency support

## Installation

```html
<script src="https://payment-gateway.example.com/sdk/payment-gateway.js"></script>
<div id="payment-container"></div>
```

## Configuration

```javascript
new PaymentGateway({
  apiUrl: "https://api.payment-gateway.example.com",
  publicKey: "your_public_key",
  containerId: "payment-container",
  onSuccess: (paymentData) => {
    console.log("Payment successful:", paymentData);
  },
  onError: (error) => {
    console.error("Payment failed:", error);
  },
});
```

## Configuration Options

| Option      | Type     | Required | Description                      |
| ----------- | -------- | -------- | -------------------------------- |
| apiUrl      | string   | Yes      | API endpoint URL                 |
| publicKey   | string   | No       | Your public API key              |
| containerId | string   | Yes      | HTML element ID for payment form |
| onSuccess   | function | No       | Callback on successful payment   |
| onError     | function | No       | Callback on payment failure      |

## Styling

The SDK uses CSS classes that can be customized:

- `.pg-container` - Main wrapper
- `.pg-form-wrapper` - Form wrapper
- `.pg-form-group` - Form field group
- `.pg-btn-submit` - Submit button
- `.pg-message` - Message display

## Security

The SDK implements:

- HMAC-SHA256 signature verification
- Idempotency key generation and validation
- CSRF protection
- Input validation and sanitization
- Secure API communication

## Payment Methods Supported

- Credit/Debit Cards
- Bank Transfers
- Digital Wallets
- UPI

## Webhook Integration

Configure webhooks in your dashboard to receive real-time payment notifications:

```javascript
POST https://your-server.com/webhooks
```

Event types:

- `payment.completed`
- `payment.failed`
- `refund.completed`

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## License

Proprietary - All rights reserved
