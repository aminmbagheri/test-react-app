"""
AWS Lambda event handlers for background processing
These handlers are triggered by AWS events (S3, EventBridge, etc.)
"""

import json
import boto3
from typing import Dict, Any

from app.services.s3_service import S3Service
from app.services.dynamodb_service import DynamoDBService
from app.services.transcribe_service import TranscribeService
from app.services.fhir_service import FHIRService
from app.config import settings


s3_service = S3Service()
dynamodb_service = DynamoDBService()
transcribe_service = TranscribeService()
fhir_service = FHIRService()


def s3_audio_upload_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler triggered when audio file is uploaded to S3
    Starts the transcription process automatically

    Event: S3 PUT event
    """
    try:
        # Parse S3 event
        for record in event['Records']:
            bucket = record['s3']['bucket']['name']
            key = record['s3']['object']['key']

            print(f"Audio file uploaded: s3://{bucket}/{key}")

            # Extract encounter ID from key (format: encounters/{encounter_id}/audio.webm)
            parts = key.split('/')
            if len(parts) >= 2 and parts[0] == 'encounters':
                encounter_id = parts[1]

                # Get encounter from DynamoDB
                encounter = dynamodb_service.get_encounter(encounter_id)
                if not encounter:
                    print(f"Encounter not found: {encounter_id}")
                    continue

                # Start transcription job
                audio_s3_uri = f"s3://{bucket}/{key}"
                job_name = f"transcribe-{encounter_id}"

                transcribe_service.start_medical_transcription(
                    job_name=job_name,
                    audio_s3_uri=audio_s3_uri,
                    output_bucket=bucket
                )

                # Update encounter status
                dynamodb_service.update_encounter(
                    encounter_id,
                    {'status': 'transcribing'}
                )

                print(f"Started transcription job: {job_name}")

        return {
            'statusCode': 200,
            'body': json.dumps({'message': 'Transcription started'})
        }

    except Exception as e:
        print(f"Error in audio upload handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


def transcription_complete_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler triggered when transcription job completes
    Processes the transcript and triggers FHIR extraction

    Event: EventBridge event from Transcribe (or S3 event for transcript upload)
    """
    try:
        # Parse event (this could be EventBridge or S3 event)
        if 'detail' in event:
            # EventBridge event
            job_name = event['detail']['TranscriptionJobName']
            status = event['detail']['TranscriptionJobStatus']
        else:
            # S3 event for transcript file
            for record in event['Records']:
                key = record['s3']['object']['key']

                # Extract job name from key
                # Format: {encounter_id}.json or medical/{job_name}.json
                if key.endswith('.json'):
                    job_name = key.split('/')[-1].replace('.json', '')
                    status = 'COMPLETED'

        print(f"Processing transcription: {job_name}, Status: {status}")

        if status != 'COMPLETED':
            print(f"Transcription job not completed: {status}")
            return {
                'statusCode': 200,
                'body': json.dumps({'message': 'Job not completed'})
            }

        # Extract encounter ID from job name
        encounter_id = job_name.replace('transcribe-', '')

        # Get encounter
        encounter = dynamodb_service.get_encounter(encounter_id)
        if not encounter:
            print(f"Encounter not found: {encounter_id}")
            return {
                'statusCode': 404,
                'body': json.dumps({'error': 'Encounter not found'})
            }

        # Get transcription job details
        job_status = transcribe_service.get_transcription_job_status(job_name)
        transcript_uri = job_status.get('transcriptFileUri')

        if not transcript_uri:
            print(f"No transcript URI found for job: {job_name}")
            return {
                'statusCode': 404,
                'body': json.dumps({'error': 'Transcript not found'})
            }

        # Download and extract transcript text
        transcript_text = transcribe_service.get_transcript_text(transcript_uri)

        # Save transcript to S3
        transcript_s3_key = f"encounters/{encounter_id}/transcript.json"
        s3_service.upload_json(transcript_s3_key, {
            'transcript': transcript_text,
            'transcriptUri': transcript_uri,
            'jobName': job_name
        })

        # Update encounter
        dynamodb_service.update_encounter(
            encounter_id,
            {
                'transcriptS3Key': transcript_s3_key,
                'status': 'extracting_fhir'
            }
        )

        print(f"Transcript saved: {transcript_s3_key}")

        # Trigger FHIR extraction
        extract_fhir_handler_logic(encounter_id, transcript_text, encounter)

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Transcript processed',
                'encounterId': encounter_id
            })
        }

    except Exception as e:
        print(f"Error in transcription complete handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


def extract_fhir_handler_logic(
    encounter_id: str,
    transcript_text: str,
    encounter: Dict[str, Any]
) -> None:
    """
    Extract FHIR data from transcript
    Can be called directly or as a separate Lambda handler
    """
    try:
        print(f"Extracting FHIR data for encounter: {encounter_id}")

        # Extract FHIR bundle
        fhir_bundle = fhir_service.transcript_to_fhir_bundle(
            transcript=transcript_text,
            encounter_id=encounter_id,
            patient_id=encounter['patientId'],
            provider_id=encounter['providerId'],
            timestamp=encounter['timestamp'],
            duration=encounter['duration'],
            location=encounter.get('geolocation')
        )

        # Save FHIR bundle to S3
        fhir_s3_key = f"encounters/{encounter_id}/fhir-bundle.json"
        s3_service.upload_json(fhir_s3_key, fhir_bundle.model_dump())

        # Update encounter
        dynamodb_service.update_encounter(
            encounter_id,
            {
                'fhirBundleS3Key': fhir_s3_key,
                'status': 'completed'
            }
        )

        print(f"FHIR extraction completed: {fhir_s3_key}")

    except Exception as e:
        print(f"Error extracting FHIR data: {str(e)}")
        # Update encounter with error status
        dynamodb_service.update_encounter(
            encounter_id,
            {'status': 'failed', 'errorMessage': str(e)}
        )
        raise


def fhir_extraction_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Standalone Lambda handler for FHIR extraction
    Can be triggered manually or by EventBridge
    """
    try:
        # Parse event
        encounter_id = event.get('encounterId')

        if not encounter_id:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'encounterId required'})
            }

        # Get encounter
        encounter = dynamodb_service.get_encounter(encounter_id)
        if not encounter:
            return {
                'statusCode': 404,
                'body': json.dumps({'error': 'Encounter not found'})
            }

        # Get transcript
        transcript_s3_key = encounter.get('transcriptS3Key')
        if not transcript_s3_key:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'No transcript available'})
            }

        transcript_data = s3_service.get_json(transcript_s3_key)
        transcript_text = transcript_data.get('transcript', '')

        # Extract FHIR data
        extract_fhir_handler_logic(encounter_id, transcript_text, encounter)

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'FHIR extraction completed',
                'encounterId': encounter_id
            })
        }

    except Exception as e:
        print(f"Error in FHIR extraction handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
