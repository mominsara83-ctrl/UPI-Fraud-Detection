# Privacy Policy

## Introduction

This Privacy Policy describes how the UPI Fraud Detection application ("we", "our", or "us") collects, uses, processes, and protects your personal information when you use our service. We are committed to protecting your privacy and ensuring the security of your data through comprehensive technical and organizational measures.

## Information We Collect

### Transaction Data
We collect the following information for fraud detection purposes:
- Transaction amount
- Merchant ID
- Device ID
- User behavior score
- Transaction timestamp
- Payment method details
- Beneficiary information

### Usage Data
We may collect information about how you use our service, including:
- IP address
- Browser type and version
- Pages visited
- Time spent on pages
- Error messages encountered
- API access patterns

### Personal Identifiable Information (PII)
When processing transactions, we may receive PII which includes:
- User name
- Email address
- Phone number
- Bank account details
- UPI ID
- Address information

## How We Use Your Information

We use the collected information for the following purposes:
1. Fraud detection and prevention using machine learning models
2. Model training and improvement with anonymized datasets
3. Service optimization and performance monitoring
4. User support and communication
5. Compliance with legal obligations and regulatory requirements
6. Generating statistical reports and analytics

## Data Protection and Security Measures

We implement comprehensive security measures to protect your data:

### Authentication and Authorization
- API key or JWT authentication for all routes
- Role-based access control (RBAC)
- Multi-factor authentication for administrative access

### Data Encryption
- TLS 1.3 encryption for data in transit
- AES-256 encryption for data at rest
- Secure key management using environment variables

### Data Masking
All PII is systematically masked in logs and monitoring systems:
- Names are masked as `MASKED_NAME`
- Email addresses are masked as `MASKED_EMAIL`
- Phone numbers are masked as `MASKED_PHONE`
- Bank account details are masked as `MASKED_ACCOUNT`
- UPI IDs are masked as `MASKED_UPI`

### Webhook Security
- HMAC signature validation for all incoming webhooks
- Payload integrity verification
- Replay attack prevention through timestamp validation

### Rate Limiting and DDoS Protection
- Per-user rate limiting using Flask-Limiter
- IP-based rate limiting for anonymous access
- Automatic blocking of suspicious patterns

### Network Security
- HTTPS enforcement on all endpoints
- CORS control with origin validation
- Firewall protection and intrusion detection

## Data Retention and Deletion Policy

### 90-Day Automatic Deletion
We automatically delete all personal identifiable information (PII) from our systems after 90 days from the date of collection. This includes:
- User names, email addresses, and phone numbers
- Bank account details and UPI IDs
- Complete address information
- Any other direct identifiers

### Extended Retention for Compliance
Non-PII transaction data may be retained for longer periods for:
- Fraud pattern analysis (up to 2 years)
- Regulatory compliance (up to 7 years)
- Statistical modeling and research (anonymized data only)

### Data Minimization
We practice data minimization by:
- Collecting only necessary information for fraud detection
- Removing PII from datasets used for model training
- Aggregating data for analytics to prevent individual identification

## Your Rights

You have the right to:
- Access your personal data upon request
- Correct inaccurate data in your records
- Request deletion of your data before the 90-day period
- Object to processing of your personal data
- Data portability in standard formats
- Withdraw consent for data processing

## Third-Party Services

We may use third-party services that collect information:
- Analytics services (Google Analytics, etc.)
- Cloud hosting providers (AWS, GCP, Azure)
- Payment processors (Razorpay, Cashfree)
- Monitoring and logging services (Sentry, DataDog)

These services have their own privacy policies and are contractually bound to protect your data.

## Children's Privacy

Our service is not intended for users under 13 years of age. We do not knowingly collect personal information from children. If we become aware that we have collected personal information from a child, we will promptly delete it.

## Changes to This Policy

We may update our Privacy Policy from time to time. We will notify you of any changes by:
- Posting the new policy on this page
- Updating the "Last Updated" date
- Sending an email notification for significant changes
- In-app notifications when applicable

This policy was last updated on October 11, 2025.

## Contact Us

If you have any questions about this Privacy Policy or our data practices, please contact us at:
- Email: privacy@upi-fraud-detection.com
- Phone: +91-XXX-XXXX-XXXX
- Address: Privacy Officer, UPI Fraud Detection, [Company Address]

For data deletion requests or privacy-related inquiries, please contact our Data Protection Officer at dpo@upi-fraud-detection.com