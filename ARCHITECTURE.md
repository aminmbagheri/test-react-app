# Healthcare Audio Transcription Application - Architecture

## Overview
Full-stack healthcare application for recording and transcribing patient encounters with FHIR data extraction.

## Technology Stack

### Frontend
- **Web**: React 18 + TypeScript
- **Mobile**: React Native (cross-platform)
- **UI Components**: AWS Amplify UI, Custom components
- **State Management**: React Context API / Redux Toolkit
- **Audio Recording**: MediaRecorder API (Web), react-native-audio-recorder (Mobile)
- **Geolocation**: Browser Geolocation API / react-native-geolocation

### Backend
- **API Framework**: FastAPI (Python)
- **Serverless**: AWS Lambda
- **API Gateway**: AWS API Gateway (REST/HTTP APIs)

### AWS Services
- **Authentication**: AWS Cognito (existing)
  - Username/Password ✓
  - Biometric (WebAuthn)
  - Face Recognition (AWS Rekognition)
- **Storage**:
  - S3 (audio files, documents)
  - DynamoDB (encounter metadata, patient data)
- **AI/ML Services**:
  - AWS Transcribe (speech-to-text)
  - AWS Comprehend Medical (FHIR extraction)
  - AWS Rekognition (face authentication)
- **Compute**: Lambda functions
- **Monitoring**: CloudWatch

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                            │
│  ┌──────────────────┐              ┌──────────────────┐        │
│  │   Web App        │              │   Mobile App     │        │
│  │  (React + TS)    │              │  (React Native)  │        │
│  └──────────────────┘              └──────────────────┘        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      AWS Cognito (Auth)                          │
│           Email/Password + Biometric + Face ID                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     AWS API Gateway                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Lambda Functions (FastAPI)                    │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐               │
│  │  Upload    │  │ Transcribe │  │   FHIR     │               │
│  │  Audio     │  │  Handler   │  │ Extractor  │               │
│  └────────────┘  └────────────┘  └────────────┘               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Data & Storage Layer                       │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐               │
│  │     S3     │  │  DynamoDB  │  │ Transcribe │               │
│  │   (Audio)  │  │ (Metadata) │  │  Service   │               │
│  └────────────┘  └────────────┘  └────────────┘               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FHIR Processing Pipeline                      │
│         AWS Comprehend Medical → FHIR Conversion                 │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

1. **Authentication**:
   - User logs in via Cognito (email/password, biometric, or face)
   - JWT token issued for API access

2. **Recording Session**:
   - Doctor/Nurse enters Patient ID
   - Clicks "Record" button
   - App captures:
     - Audio stream (continuous recording)
     - Geolocation (latitude/longitude)
     - Start timestamp
   - "Stop" button ends recording, calculates duration

3. **Data Submission**:
   - Audio file → S3 bucket
   - Metadata → DynamoDB:
     ```json
     {
       "encounterId": "uuid",
       "providerId": "cognito-user-id",
       "patientId": "patient-123",
       "audioS3Key": "encounters/uuid.webm",
       "timestamp": "2025-12-14T10:30:00Z",
       "duration": 1234,
       "geolocation": {
         "latitude": 37.7749,
         "longitude": -122.4194
       },
       "status": "processing"
     }
     ```

4. **Transcription Pipeline**:
   - S3 upload triggers Lambda
   - Lambda initiates AWS Transcribe job
   - Transcribe completes → triggers another Lambda
   - Transcript saved to DynamoDB and S3

5. **FHIR Extraction**:
   - Lambda processes transcript with Comprehend Medical
   - Extracts medical entities (diagnoses, medications, procedures)
   - Converts to FHIR resources:
     - Encounter
     - Condition
     - MedicationRequest
     - Procedure
   - Stores FHIR bundle in DynamoDB/S3

## Database Schema

### DynamoDB Tables

**EncountersTable**:
- PK: `encounterId` (UUID)
- SK: `timestamp`
- Attributes: providerId, patientId, audioS3Key, duration, geolocation, status, transcriptS3Key, fhirBundleS3Key

**PatientsTable**:
- PK: `patientId`
- Attributes: name, dob, mrn, etc.

**ProvidersTable**:
- PK: `providerId` (Cognito User ID)
- Attributes: name, role, specialty, facilityId

## API Endpoints (FastAPI)

### Encounter Endpoints
```python
POST   /api/encounters                 # Create new encounter
GET    /api/encounters/{id}            # Get encounter details
PUT    /api/encounters/{id}            # Update encounter
GET    /api/encounters                 # List encounters (with filters)

POST   /api/encounters/{id}/audio      # Upload audio
GET    /api/encounters/{id}/transcript # Get transcript
GET    /api/encounters/{id}/fhir       # Get FHIR data
```

### Patient Endpoints
```python
GET    /api/patients/{id}              # Get patient info
POST   /api/patients                   # Create patient
```

### Provider Endpoints
```python
GET    /api/providers/me               # Get current provider info
```

## Lambda Functions

1. **EncounterAPI** (FastAPI in Lambda)
   - Handles all API requests
   - Validates JWT tokens
   - CRUD operations

2. **AudioUploadHandler**
   - Generates presigned S3 URLs
   - Validates file types

3. **TranscriptionTrigger**
   - S3 event trigger
   - Starts Transcribe job

4. **TranscriptionProcessor**
   - Handles Transcribe completion
   - Saves transcript
   - Triggers FHIR extraction

5. **FHIRExtractor**
   - Uses Comprehend Medical
   - Converts to FHIR format
   - Stores results

## Security Considerations

1. **Authentication**: Multi-factor with Cognito
2. **Authorization**: Role-based access (doctor, nurse, admin)
3. **HIPAA Compliance**:
   - Encrypted S3 buckets (AES-256)
   - Encrypted DynamoDB tables
   - VPC for Lambda functions
   - Audit logs in CloudWatch
4. **Data Privacy**: PHI handling per HIPAA requirements

## Mobile App Considerations

- React Native for iOS/Android
- Shared business logic with web
- Native modules for:
  - Biometric authentication
  - High-quality audio recording
  - Background recording support

## Development Phases

### Phase 1: Core Web App (Current)
- ✓ Cognito authentication
- Convert to TypeScript
- Build recording UI
- Implement audio recording
- Geolocation capture

### Phase 2: Backend Infrastructure
- FastAPI application
- Lambda deployment
- S3 + DynamoDB setup
- API Gateway configuration

### Phase 3: AI/ML Integration
- AWS Transcribe integration
- Comprehend Medical setup
- FHIR extraction pipeline

### Phase 4: Mobile App
- React Native setup
- Platform-specific features
- Shared API client

### Phase 5: Production Ready
- Error handling
- Monitoring & logging
- Performance optimization
- Security audit
- HIPAA compliance review

## Next Steps

1. Convert React app to TypeScript
2. Build patient encounter UI
3. Implement audio recording
4. Create Python backend
5. Deploy to AWS
