from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional, List
from uuid import uuid4

from app.models.encounter import (
    EncounterCreate,
    Encounter,
    EncounterResponse,
    TranscriptResponse
)
from app.services.s3_service import S3Service
from app.services.dynamodb_service import DynamoDBService
from app.services.transcribe_service import TranscribeService
from app.services.fhir_service import FHIRService
from app.config import settings

router = APIRouter(prefix="/encounters", tags=["encounters"])

# Initialize services
s3_service = S3Service()
dynamodb_service = DynamoDBService()
transcribe_service = TranscribeService()
fhir_service = FHIRService()


def get_current_user(authorization: Optional[str] = Header(None)) -> str:
    """
    Extract user ID from JWT token in Authorization header
    In production, this would validate the Cognito JWT token
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # For now, just extract bearer token (in production, validate JWT)
    if authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "")
        # TODO: Validate token with Cognito and extract user ID
        return "mock-user-id"  # Replace with actual user ID from token

    raise HTTPException(status_code=401, detail="Invalid authentication")


@router.post("", response_model=EncounterResponse)
async def create_encounter(
    encounter_data: EncounterCreate,
    user_id: str = Depends(get_current_user)
):
    """
    Create a new encounter and generate presigned URL for audio upload
    """
    try:
        # Generate encounter ID
        encounter_id = str(uuid4())

        # Create S3 key for audio file
        audio_s3_key = f"encounters/{encounter_id}/audio.webm"

        # Create encounter object
        encounter = Encounter(
            encounterId=encounter_id,
            providerId=user_id,
            patientId=encounter_data.patientId,
            timestamp=encounter_data.timestamp,
            duration=encounter_data.duration,
            geolocation=encounter_data.geolocation,
            status="processing",
            audioS3Key=audio_s3_key
        )

        # Save to DynamoDB
        dynamodb_service.create_encounter(encounter)

        # Generate presigned URL for audio upload
        upload_url = s3_service.generate_presigned_upload_url(
            audio_s3_key,
            content_type="audio/webm"
        )

        return EncounterResponse(
            encounterId=encounter_id,
            uploadUrl=upload_url,
            message="Encounter created successfully. Upload audio to the provided URL."
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{encounter_id}", response_model=Encounter)
async def get_encounter(
    encounter_id: str,
    user_id: str = Depends(get_current_user)
):
    """
    Get encounter details by ID
    """
    try:
        encounter = dynamodb_service.get_encounter(encounter_id)

        if not encounter:
            raise HTTPException(status_code=404, detail="Encounter not found")

        # Verify user has access (provider who created it)
        if encounter['providerId'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        return encounter

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("", response_model=List[Encounter])
async def list_encounters(
    limit: int = 50,
    user_id: str = Depends(get_current_user)
):
    """
    List encounters for the current provider
    """
    try:
        encounters = dynamodb_service.list_encounters_by_provider(
            user_id,
            limit=limit
        )
        return encounters

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{encounter_id}/transcribe")
async def start_transcription(
    encounter_id: str,
    user_id: str = Depends(get_current_user)
):
    """
    Start transcription for an encounter
    This would typically be triggered automatically via S3 event
    """
    try:
        # Get encounter
        encounter = dynamodb_service.get_encounter(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail="Encounter not found")

        # Verify access
        if encounter['providerId'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        # Start transcription job
        audio_s3_key = encounter.get('audioS3Key')
        if not audio_s3_key:
            raise HTTPException(status_code=400, detail="No audio file uploaded")

        audio_s3_uri = f"s3://{settings.s3_bucket_name}/{audio_s3_key}"
        job_name = f"transcribe-{encounter_id}"

        transcribe_service.start_medical_transcription(
            job_name=job_name,
            audio_s3_uri=audio_s3_uri,
            output_bucket=settings.s3_bucket_name
        )

        # Update encounter status
        dynamodb_service.update_encounter(
            encounter_id,
            {'status': 'transcribing'}
        )

        return {"message": "Transcription started", "jobName": job_name}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{encounter_id}/transcript", response_model=TranscriptResponse)
async def get_transcript(
    encounter_id: str,
    user_id: str = Depends(get_current_user)
):
    """
    Get transcript for an encounter
    """
    try:
        # Get encounter
        encounter = dynamodb_service.get_encounter(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail="Encounter not found")

        # Verify access
        if encounter['providerId'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        # Get transcript from S3
        transcript_s3_key = encounter.get('transcriptS3Key')
        if not transcript_s3_key:
            raise HTTPException(
                status_code=404,
                detail="Transcript not available yet"
            )

        transcript_data = s3_service.get_json(transcript_s3_key)
        if not transcript_data:
            raise HTTPException(status_code=404, detail="Transcript not found")

        return TranscriptResponse(
            encounterId=encounter_id,
            transcript=transcript_data.get('transcript', ''),
            confidence=transcript_data.get('confidence'),
            status=encounter.get('status', 'unknown')
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{encounter_id}/fhir")
async def get_fhir_bundle(
    encounter_id: str,
    user_id: str = Depends(get_current_user)
):
    """
    Get FHIR bundle for an encounter
    """
    try:
        # Get encounter
        encounter = dynamodb_service.get_encounter(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail="Encounter not found")

        # Verify access
        if encounter['providerId'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        # Get FHIR bundle from S3
        fhir_s3_key = encounter.get('fhirBundleS3Key')
        if not fhir_s3_key:
            raise HTTPException(
                status_code=404,
                detail="FHIR data not available yet"
            )

        fhir_bundle = s3_service.get_json(fhir_s3_key)
        if not fhir_bundle:
            raise HTTPException(status_code=404, detail="FHIR bundle not found")

        return fhir_bundle

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{encounter_id}/extract-fhir")
async def extract_fhir_data(
    encounter_id: str,
    user_id: str = Depends(get_current_user)
):
    """
    Extract FHIR data from transcript
    This would typically be triggered automatically after transcription
    """
    try:
        # Get encounter
        encounter = dynamodb_service.get_encounter(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail="Encounter not found")

        # Verify access
        if encounter['providerId'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        # Get transcript
        transcript_s3_key = encounter.get('transcriptS3Key')
        if not transcript_s3_key:
            raise HTTPException(
                status_code=400,
                detail="Transcript not available"
            )

        transcript_data = s3_service.get_json(transcript_s3_key)
        transcript = transcript_data.get('transcript', '')

        # Extract FHIR data
        fhir_bundle = fhir_service.transcript_to_fhir_bundle(
            transcript=transcript,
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

        return {
            "message": "FHIR data extracted successfully",
            "fhirBundleS3Key": fhir_s3_key
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{encounter_id}")
async def delete_encounter(
    encounter_id: str,
    user_id: str = Depends(get_current_user)
):
    """
    Delete an encounter and associated data
    """
    try:
        # Get encounter
        encounter = dynamodb_service.get_encounter(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail="Encounter not found")

        # Verify access
        if encounter['providerId'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        # Delete S3 objects
        if encounter.get('audioS3Key'):
            s3_service.delete_object(encounter['audioS3Key'])
        if encounter.get('transcriptS3Key'):
            s3_service.delete_object(encounter['transcriptS3Key'])
        if encounter.get('fhirBundleS3Key'):
            s3_service.delete_object(encounter['fhirBundleS3Key'])

        # Delete DynamoDB record
        dynamodb_service.delete_encounter(encounter_id)

        return {"message": "Encounter deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
