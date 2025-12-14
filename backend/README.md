# Healthcare Audio Transcription API - Backend

FastAPI backend for the Healthcare Audio Transcription application.

## Features

- RESTful API for encounter management
- AWS S3 integration for audio storage
- AWS Transcribe Medical for audio-to-text conversion
- AWS Comprehend Medical for medical entity extraction
- FHIR-compliant data extraction
- DynamoDB for metadata storage
- AWS Lambda ready deployment

## Local Development

### Prerequisites

- Python 3.9+
- AWS CLI configured with credentials
- AWS account with access to:
  - S3
  - DynamoDB
  - Transcribe Medical
  - Comprehend Medical
  - Cognito

### Setup

1. Create a virtual environment:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create `.env` file:
```bash
cp .env.example .env
# Edit .env with your AWS configuration
```

4. Run the development server:
```bash
python -m app.main
# or
uvicorn app.main:app --reload
```

The API will be available at http://localhost:8000

API documentation: http://localhost:8000/docs

## API Endpoints

### Encounters

- `POST /api/encounters` - Create new encounter and get upload URL
- `GET /api/encounters/{id}` - Get encounter details
- `GET /api/encounters` - List encounters for current user
- `POST /api/encounters/{id}/transcribe` - Start transcription
- `GET /api/encounters/{id}/transcript` - Get transcript
- `GET /api/encounters/{id}/fhir` - Get FHIR bundle
- `POST /api/encounters/{id}/extract-fhir` - Extract FHIR data
- `DELETE /api/encounters/{id}` - Delete encounter

### Health

- `GET /health` - Health check endpoint
- `GET /` - API information

## AWS Infrastructure Setup

### 1. Create S3 Bucket

```bash
aws s3 mb s3://healthcare-audio-recordings --region us-east-1
```

Enable encryption:
```bash
aws s3api put-bucket-encryption \
  --bucket healthcare-audio-recordings \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'
```

### 2. Create DynamoDB Tables

**Encounters Table:**
```bash
aws dynamodb create-table \
  --table-name HealthcareEncounters \
  --attribute-definitions \
    AttributeName=encounterId,AttributeType=S \
  --key-schema \
    AttributeName=encounterId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region us-east-1
```

**Patients Table:**
```bash
aws dynamodb create-table \
  --table-name HealthcarePatients \
  --attribute-definitions \
    AttributeName=patientId,AttributeType=S \
  --key-schema \
    AttributeName=patientId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region us-east-1
```

**Providers Table:**
```bash
aws dynamodb create-table \
  --table-name HealthcareProviders \
  --attribute-definitions \
    AttributeName=providerId,AttributeType=S \
  --key-schema \
    AttributeName=providerId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region us-east-1
```

Enable encryption on all tables:
```bash
aws dynamodb update-table \
  --table-name HealthcareEncounters \
  --sse-specification Enabled=true,SSEType=KMS
```

### 3. Lambda Deployment

Install Serverless Framework:
```bash
npm install -g serverless
```

Deploy to Lambda:
```bash
serverless deploy
```

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ API Gateway │
└──────┬──────┘
       │
       ▼
┌─────────────┐     ┌─────────────┐
│   Lambda    │────▶│     S3      │
│  (FastAPI)  │     │   (Audio)   │
└──────┬──────┘     └─────────────┘
       │
       ├────────────┐
       │            │
       ▼            ▼
┌─────────────┐  ┌─────────────┐
│  DynamoDB   │  │ Transcribe  │
│ (Metadata)  │  │  Medical    │
└─────────────┘  └──────┬──────┘
                        │
                        ▼
                 ┌─────────────┐
                 │ Comprehend  │
                 │   Medical   │
                 │   (FHIR)    │
                 └─────────────┘
```

## Security

- All S3 buckets use AES-256 encryption
- DynamoDB tables use AWS KMS encryption
- API requires JWT authentication via AWS Cognito
- HIPAA-compliant data handling
- All data in transit uses TLS 1.2+

## Testing

Run tests:
```bash
pytest tests/
```

## Production Deployment

1. Set environment variables in AWS Lambda
2. Configure VPC for Lambda (if needed)
3. Set up CloudWatch logging
4. Configure API Gateway with custom domain
5. Enable CloudWatch alarms for monitoring
6. Set up AWS X-Ray for tracing

## License

Proprietary - Healthcare Application
