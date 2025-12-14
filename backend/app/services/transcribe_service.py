import boto3
import time
from typing import Optional, Dict, Any
from app.config import settings


class TranscribeService:
    """Service for AWS Transcribe Medical"""

    def __init__(self):
        self.transcribe_client = boto3.client(
            'transcribe',
            region_name=settings.aws_region
        )

    def start_medical_transcription(
        self,
        job_name: str,
        audio_s3_uri: str,
        output_bucket: str,
        language_code: str = "en-US",
        specialty: str = "PRIMARYCARE",
        audio_format: str = "webm"
    ) -> str:
        """
        Start a medical transcription job

        Args:
            job_name: Unique name for the transcription job
            audio_s3_uri: S3 URI of the audio file (s3://bucket/key)
            output_bucket: S3 bucket for output
            language_code: Language of the audio
            specialty: Medical specialty (PRIMARYCARE, CARDIOLOGY, etc.)
            audio_format: Audio format (webm, mp3, mp4, wav, flac)

        Returns:
            Job name
        """
        try:
            response = self.transcribe_client.start_medical_transcription_job(
                MedicalTranscriptionJobName=job_name,
                LanguageCode=language_code,
                MediaFormat=audio_format,
                Media={'MediaFileUri': audio_s3_uri},
                OutputBucketName=output_bucket,
                Specialty=specialty,
                Type='CONVERSATION'  # CONVERSATION or DICTATION
            )
            return response['MedicalTranscriptionJob']['MedicalTranscriptionJobName']
        except Exception as e:
            raise Exception(f"Error starting medical transcription: {str(e)}")

    def get_transcription_job_status(self, job_name: str) -> Dict[str, Any]:
        """
        Get the status of a transcription job

        Args:
            job_name: Name of the transcription job

        Returns:
            Job status dictionary
        """
        try:
            response = self.transcribe_client.get_medical_transcription_job(
                MedicalTranscriptionJobName=job_name
            )
            job = response['MedicalTranscriptionJob']
            return {
                'jobName': job['MedicalTranscriptionJobName'],
                'status': job['TranscriptionJobStatus'],
                'transcriptFileUri': job.get('Transcript', {}).get('TranscriptFileUri'),
                'creationTime': job.get('CreationTime'),
                'completionTime': job.get('CompletionTime'),
                'failureReason': job.get('FailureReason')
            }
        except Exception as e:
            raise Exception(f"Error getting transcription job status: {str(e)}")

    def wait_for_transcription(
        self,
        job_name: str,
        max_wait_seconds: int = 300,
        poll_interval: int = 10
    ) -> Dict[str, Any]:
        """
        Wait for transcription job to complete

        Args:
            job_name: Name of the transcription job
            max_wait_seconds: Maximum time to wait
            poll_interval: Seconds between status checks

        Returns:
            Final job status
        """
        start_time = time.time()
        while time.time() - start_time < max_wait_seconds:
            status = self.get_transcription_job_status(job_name)

            if status['status'] == 'COMPLETED':
                return status
            elif status['status'] == 'FAILED':
                raise Exception(f"Transcription failed: {status.get('failureReason')}")

            time.sleep(poll_interval)

        raise Exception(f"Transcription timeout after {max_wait_seconds} seconds")

    def get_transcript_text(self, transcript_uri: str) -> Optional[str]:
        """
        Download and extract transcript text from S3

        Args:
            transcript_uri: S3 URI of the transcript JSON file

        Returns:
            Transcript text
        """
        try:
            import json
            import boto3

            # Parse S3 URI
            if not transcript_uri.startswith('s3://'):
                raise ValueError("Invalid S3 URI")

            parts = transcript_uri.replace('s3://', '').split('/', 1)
            bucket = parts[0]
            key = parts[1]

            # Download transcript JSON
            s3_client = boto3.client('s3', region_name=settings.aws_region)
            response = s3_client.get_object(Bucket=bucket, Key=key)
            transcript_json = json.loads(response['Body'].read().decode('utf-8'))

            # Extract text
            transcript_text = transcript_json['results']['transcripts'][0]['transcript']
            return transcript_text
        except Exception as e:
            raise Exception(f"Error getting transcript text: {str(e)}")

    def delete_transcription_job(self, job_name: str) -> bool:
        """Delete a transcription job"""
        try:
            self.transcribe_client.delete_medical_transcription_job(
                MedicalTranscriptionJobName=job_name
            )
            return True
        except Exception as e:
            print(f"Error deleting transcription job: {str(e)}")
            return False
