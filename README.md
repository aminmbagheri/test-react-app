# Healthcare Audio Transcription Application

A full-stack HIPAA-compliant healthcare application for recording patient encounters, transcribing audio to text, and extracting FHIR-formatted medical data.

## Features

- **Secure Authentication**: AWS Cognito with support for email/password, biometric, and face recognition
- **Audio Recording**: Real-time patient encounter recording with geolocation tracking
- **Medical Transcription**: AWS Transcribe Medical for accurate speech-to-text conversion
- **FHIR Extraction**: Automated extraction of FHIR-compliant medical data using AWS Comprehend Medical
- **Cloud Storage**: Encrypted storage of audio files and metadata in AWS S3 and DynamoDB
- **Modern Stack**: React + TypeScript frontend, Python FastAPI backend, AWS serverless infrastructure

## Technology Stack

### Frontend
- React 18 with TypeScript
- AWS Amplify UI Components
- AWS Cognito Authentication
- MediaRecorder API for audio capture
- Geolocation API

### Backend
- Python 3.9+
- FastAPI (REST API)
- AWS Lambda (Serverless)
- AWS Services:
  - S3 (Audio storage)
  - DynamoDB (Metadata)
  - Transcribe Medical (Speech-to-text)
  - Comprehend Medical (Medical entity extraction)
  - Cognito (Authentication)

## Project Structure

```
.
├── src/                      # Frontend React application
│   ├── components/          # React components
│   │   ├── AudioRecorder.tsx
│   │   ├── PatientForm.tsx
│   │   └── EncounterRecorder.tsx
│   ├── services/            # API services
│   │   └── api.ts
│   ├── types/               # TypeScript type definitions
│   │   └── index.ts
│   └── App.tsx              # Main application component
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── models/         # Data models
│   │   ├── services/       # AWS service integrations
│   │   ├── config.py       # Configuration
│   │   └── main.py         # FastAPI application
│   ├── lambda_handlers.py  # AWS Lambda event handlers
│   └── requirements.txt    # Python dependencies
├── ARCHITECTURE.md         # System architecture documentation
└── DEPLOYMENT.md          # Deployment guide

```

## Quick Start

### Prerequisites
- Node.js 18+
- Python 3.9+
- AWS Account
- AWS CLI configured

### Frontend Development

```bash
# Install dependencies
npm install

# Start development server
npm start
# Opens http://localhost:3000

# Build for production
npm run build

# Run tests
npm test
```

### Backend Development

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env with your AWS configuration

# Run development server
python -m app.main
# API available at http://localhost:8000
# API docs at http://localhost:8000/docs
```

## Usage Flow

1. **Authentication**: User logs in via AWS Cognito
2. **Start Encounter**: Provider enters patient ID and starts a new encounter
3. **Record Audio**: Click "Start Recording" to capture the medical encounter
4. **Stop Recording**: Click "Stop Recording" when the encounter is complete
5. **Automatic Processing**:
   - Audio is uploaded to S3
   - AWS Transcribe Medical converts audio to text
   - AWS Comprehend Medical extracts medical entities
   - FHIR bundle is generated with structured medical data
6. **View Results**: Access transcript and FHIR data via API

## Key Components

### Frontend Components

- **EncounterRecorder**: Main container managing the encounter workflow
- **PatientForm**: Collects patient ID before starting encounter
- **AudioRecorder**: Handles audio recording with MediaRecorder API

### Backend Services

- **S3Service**: Manages file uploads/downloads with presigned URLs
- **DynamoDBService**: CRUD operations for encounter metadata
- **TranscribeService**: Initiates and manages transcription jobs
- **FHIRService**: Extracts medical entities and converts to FHIR format

### Lambda Handlers

- **s3_audio_upload_handler**: Triggered when audio is uploaded
- **transcription_complete_handler**: Processes completed transcriptions
- **fhir_extraction_handler**: Extracts FHIR data from transcripts

## Data Flow

```
User Records Audio
       ↓
Frontend → S3 (Audio Upload)
       ↓
Lambda Trigger → Start Transcribe Job
       ↓
Transcribe Medical → Generate Transcript
       ↓
Lambda Trigger → Extract Medical Entities
       ↓
Comprehend Medical → FHIR Conversion
       ↓
Store FHIR Bundle in S3 + DynamoDB
```

## Security & Compliance

- **HIPAA Compliant**: All AWS services configured for HIPAA compliance
- **Encryption**:
  - At rest: AES-256 for S3, KMS for DynamoDB
  - In transit: TLS 1.2+
- **Authentication**: AWS Cognito with MFA support
- **Access Control**: Role-based access with IAM policies
- **Audit Logging**: CloudTrail for all API calls

## Environment Variables

### Frontend (.env)
```
REACT_APP_API_BASE_URL=https://your-api-url.amazonaws.com
```

### Backend (.env)
```
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-bucket-name
DYNAMODB_ENCOUNTERS_TABLE=HealthcareEncounters
COGNITO_USER_POOL_ID=your-pool-id
```

## Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md) for complete deployment instructions.

Quick deploy:
```bash
# Frontend
amplify publish

# Backend
cd backend
sam build
sam deploy --guided
```

## Architecture

See [ARCHITECTURE.md](./ARCHITECTURE.md) for detailed system architecture and design decisions.

## API Documentation

Once the backend is running, access interactive API documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Future Enhancements

- [ ] Biometric authentication (fingerprint, face ID)
- [ ] React Native mobile app
- [ ] Real-time transcription
- [ ] Analytics dashboard
- [ ] Patient portal
- [ ] EHR system integration (HL7 FHIR)
- [ ] Multi-language support
- [ ] Offline mode with sync

## Contributing

This is a proprietary healthcare application. For contribution guidelines, please contact the development team.

## License

Proprietary - All Rights Reserved

## Support

For issues and questions:
- Check CloudWatch Logs for backend issues
- Review browser console for frontend errors
- Contact: support@yourhealthcareorg.com
