# Healthcare Audio Transcription App - Deployment Guide

## Overview

This guide covers deploying the full-stack healthcare audio transcription application to AWS.

## Architecture Summary

- **Frontend**: React + TypeScript (hosted on S3 + CloudFront or Amplify Hosting)
- **Backend**: FastAPI on AWS Lambda (via API Gateway)
- **Authentication**: AWS Cognito
- **Storage**: S3 (audio files), DynamoDB (metadata)
- **AI Services**: AWS Transcribe Medical, AWS Comprehend Medical
- **Deployment**: AWS Amplify (frontend), Lambda (backend)

## Prerequisites

- AWS Account with appropriate permissions
- AWS CLI installed and configured
- Node.js 18+ and npm
- Python 3.9+
- Amplify CLI installed (`npm install -g @aws-amplify/cli`)

## Step 1: AWS Account Setup

### 1.1 Configure AWS CLI

```bash
aws configure
# Enter your AWS Access Key ID, Secret Access Key, and region (us-east-1)
```

### 1.2 Create IAM Permissions

Ensure your IAM user/role has permissions for:
- S3 (full access)
- DynamoDB (full access)
- Lambda (full access)
- API Gateway (full access)
- Cognito (full access)
- Transcribe (full access)
- Comprehend Medical (full access)
- CloudFormation (full access)
- IAM (role creation)

## Step 2: Backend Deployment

### 2.1 Create S3 Bucket

```bash
# Create bucket for audio storage
aws s3 mb s3://healthcare-audio-recordings-YOUR-ACCOUNT-ID --region us-east-1

# Enable encryption
aws s3api put-bucket-encryption \
  --bucket healthcare-audio-recordings-YOUR-ACCOUNT-ID \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'

# Enable versioning
aws s3api put-bucket-versioning \
  --bucket healthcare-audio-recordings-YOUR-ACCOUNT-ID \
  --versioning-configuration Status=Enabled

# Block public access
aws s3api put-public-access-block \
  --bucket healthcare-audio-recordings-YOUR-ACCOUNT-ID \
  --public-access-block-configuration \
    "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
```

### 2.2 Create DynamoDB Tables

```bash
# Encounters table
aws dynamodb create-table \
  --table-name HealthcareEncounters \
  --attribute-definitions \
    AttributeName=encounterId,AttributeType=S \
  --key-schema \
    AttributeName=encounterId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --sse-specification Enabled=true,SSEType=KMS \
  --region us-east-1

# Patients table
aws dynamodb create-table \
  --table-name HealthcarePatients \
  --attribute-definitions \
    AttributeName=patientId,AttributeType=S \
  --key-schema \
    AttributeName=patientId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --sse-specification Enabled=true,SSEType=KMS \
  --region us-east-1

# Providers table
aws dynamodb create-table \
  --table-name HealthcareProviders \
  --attribute-definitions \
    AttributeName=providerId,AttributeType=S \
  --key-schema \
    AttributeName=providerId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --sse-specification Enabled=true,SSEType=KMS \
  --region us-east-1
```

### 2.3 Deploy Lambda Functions

#### Option A: Using AWS SAM (Recommended)

Create `backend/template.yaml`:

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Resources:
  HealthcareAPI:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: healthcare-api
      CodeUri: .
      Handler: app.main.handler
      Runtime: python3.9
      Timeout: 30
      MemorySize: 512
      Environment:
        Variables:
          AWS_REGION: us-east-1
          S3_BUCKET_NAME: healthcare-audio-recordings-YOUR-ACCOUNT-ID
          DYNAMODB_ENCOUNTERS_TABLE: HealthcareEncounters
          DYNAMODB_PATIENTS_TABLE: HealthcarePatients
          DYNAMODB_PROVIDERS_TABLE: HealthcareProviders
      Policies:
        - S3FullAccessPolicy:
            BucketName: healthcare-audio-recordings-YOUR-ACCOUNT-ID
        - DynamoDBCrudPolicy:
            TableName: HealthcareEncounters
        - DynamoDBCrudPolicy:
            TableName: HealthcarePatients
        - DynamoDBCrudPolicy:
            TableName: HealthcareProviders
        - Statement:
          - Effect: Allow
            Action:
              - transcribe:*
              - comprehendmedical:*
            Resource: '*'
      Events:
        ApiEvent:
          Type: HttpApi
          Properties:
            Path: /{proxy+}
            Method: ANY

  AudioUploadTrigger:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: healthcare-audio-upload-trigger
      CodeUri: .
      Handler: lambda_handlers.s3_audio_upload_handler
      Runtime: python3.9
      Timeout: 60
      Environment:
        Variables:
          AWS_REGION: us-east-1
          S3_BUCKET_NAME: healthcare-audio-recordings-YOUR-ACCOUNT-ID
          DYNAMODB_ENCOUNTERS_TABLE: HealthcareEncounters
      Events:
        S3Event:
          Type: S3
          Properties:
            Bucket: !Ref AudioBucket
            Events: s3:ObjectCreated:*
            Filter:
              S3Key:
                Rules:
                  - Name: prefix
                    Value: encounters/
                  - Name: suffix
                    Value: audio.webm

  TranscriptionCompleteHandler:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: healthcare-transcription-complete
      CodeUri: .
      Handler: lambda_handlers.transcription_complete_handler
      Runtime: python3.9
      Timeout: 300

  AudioBucket:
    Type: AWS::S3::Bucket
    Properties:
      BucketName: healthcare-audio-recordings-YOUR-ACCOUNT-ID
```

Deploy:
```bash
cd backend
sam build
sam deploy --guided
```

#### Option B: Manual Lambda Deployment

```bash
cd backend

# Create deployment package
pip install -r requirements.txt -t package/
cp -r app package/
cp lambda_handlers.py package/
cd package
zip -r ../deployment-package.zip .
cd ..

# Create Lambda function
aws lambda create-function \
  --function-name healthcare-api \
  --runtime python3.9 \
  --role arn:aws:iam::YOUR-ACCOUNT-ID:role/lambda-execution-role \
  --handler app.main.handler \
  --zip-file fileb://deployment-package.zip \
  --timeout 30 \
  --memory-size 512
```

### 2.4 Create API Gateway

```bash
# Create HTTP API
aws apigatewayv2 create-api \
  --name healthcare-api \
  --protocol-type HTTP \
  --target arn:aws:lambda:us-east-1:YOUR-ACCOUNT-ID:function:healthcare-api
```

## Step 3: Frontend Deployment

### 3.1 Configure Amplify

The app already has Amplify configured. Update the API endpoint:

Create `.env` in the root:
```bash
REACT_APP_API_BASE_URL=https://your-api-gateway-url.execute-api.us-east-1.amazonaws.com/api
```

### 3.2 Build Frontend

```bash
npm install
npm run build
```

### 3.3 Deploy to Amplify Hosting

```bash
# Initialize Amplify (if not already done)
amplify init

# Add hosting
amplify add hosting

# Choose: Hosting with Amplify Console
# Choose: Manual deployment

# Publish
amplify publish
```

Or deploy the `build` folder to S3 + CloudFront:

```bash
# Create S3 bucket for hosting
aws s3 mb s3://healthcare-app-frontend

# Upload build
aws s3 sync build/ s3://healthcare-app-frontend --delete

# Configure for static hosting
aws s3 website s3://healthcare-app-frontend \
  --index-document index.html \
  --error-document index.html
```

## Step 4: Configure Environment Variables

Update `src/aws-exports.js` with your Cognito configuration (auto-generated by Amplify).

Update frontend API endpoint in `.env`:
```
REACT_APP_API_BASE_URL=https://your-api-id.execute-api.us-east-1.amazonaws.com
```

## Step 5: Set Up Event Triggers

### 5.1 S3 Event for Audio Upload

This is configured in SAM template, or manually:

```bash
aws s3api put-bucket-notification-configuration \
  --bucket healthcare-audio-recordings-YOUR-ACCOUNT-ID \
  --notification-configuration file://s3-notification.json
```

`s3-notification.json`:
```json
{
  "LambdaFunctionConfigurations": [
    {
      "LambdaFunctionArn": "arn:aws:lambda:us-east-1:YOUR-ACCOUNT-ID:function:healthcare-audio-upload-trigger",
      "Events": ["s3:ObjectCreated:*"],
      "Filter": {
        "Key": {
          "FilterRules": [
            {"Name": "prefix", "Value": "encounters/"},
            {"Name": "suffix", "Value": "audio.webm"}
          ]
        }
      }
    }
  ]
}
```

### 5.2 EventBridge for Transcribe Completion

Create EventBridge rule:

```bash
aws events put-rule \
  --name healthcare-transcription-complete \
  --event-pattern '{
    "source": ["aws.transcribe"],
    "detail-type": ["Transcribe Job State Change"],
    "detail": {
      "TranscriptionJobStatus": ["COMPLETED", "FAILED"]
    }
  }' \
  --state ENABLED

aws events put-targets \
  --rule healthcare-transcription-complete \
  --targets Id=1,Arn=arn:aws:lambda:us-east-1:YOUR-ACCOUNT-ID:function:healthcare-transcription-complete
```

## Step 6: Testing

### 6.1 Test Backend

```bash
# Test health endpoint
curl https://your-api-url.execute-api.us-east-1.amazonaws.com/health

# Test with authentication
# Get JWT token from Cognito, then:
curl -H "Authorization: Bearer YOUR-JWT-TOKEN" \
  https://your-api-url.execute-api.us-east-1.amazonaws.com/api/encounters
```

### 6.2 Test Frontend

1. Open the deployed app URL
2. Sign up / Sign in with Cognito
3. Enter a patient ID
4. Start recording
5. Stop recording
6. Check CloudWatch logs for:
   - Audio upload to S3
   - Transcription job started
   - FHIR extraction completed

## Step 7: Monitoring

### 7.1 CloudWatch Dashboards

Create a dashboard to monitor:
- Lambda invocations
- API Gateway requests
- DynamoDB read/write capacity
- Transcribe job status
- Error rates

### 7.2 CloudWatch Alarms

Set up alarms for:
- High error rates
- Failed transcription jobs
- DynamoDB throttling
- Lambda timeouts

## Step 8: Security Hardening

### 8.1 Enable CloudTrail

```bash
aws cloudtrail create-trail \
  --name healthcare-audit-trail \
  --s3-bucket-name healthcare-cloudtrail-logs
```

### 8.2 Enable AWS Config

For HIPAA compliance monitoring.

### 8.3 Enable GuardDuty

```bash
aws guardduty create-detector --enable
```

## Step 9: HIPAA Compliance

1. Sign AWS Business Associate Agreement (BAA)
2. Enable encryption at rest for all services
3. Enable encryption in transit (TLS 1.2+)
4. Configure audit logging
5. Implement access controls
6. Regular security assessments

## Costs Estimate

Monthly costs (approximate):
- S3 storage: ~$0.10 per GB
- DynamoDB: Pay-per-request pricing
- Lambda: ~$0.20 per 1M requests
- Transcribe Medical: ~$2.50 per hour of audio
- Comprehend Medical: ~$0.01 per 100 characters
- API Gateway: ~$1 per million requests

Estimated monthly cost for 1000 encounters (10 min each):
- Transcribe: ~$42
- Storage: ~$2
- Lambda + API Gateway: ~$5
- DynamoDB: ~$3
- **Total: ~$52/month**

## Troubleshooting

### Issue: CORS errors
- Check API Gateway CORS configuration
- Verify frontend origin is in CORS allow list

### Issue: Authentication fails
- Check Cognito user pool configuration
- Verify JWT token is being sent correctly

### Issue: Transcription fails
- Check audio format (must be webm, mp3, mp4, wav, or flac)
- Verify IAM permissions for Lambda
- Check CloudWatch logs

### Issue: FHIR extraction incomplete
- Check Comprehend Medical service limits
- Verify transcript quality
- Review CloudWatch logs for errors

## Next Steps

1. Add biometric authentication
2. Implement mobile app (React Native)
3. Add real-time transcription
4. Implement analytics dashboard
5. Add patient portal
6. Integrate with EHR systems (HL7 FHIR endpoints)

## Support

For issues and questions, check:
- CloudWatch Logs
- AWS Support
- Application logs in CloudWatch Log Groups
