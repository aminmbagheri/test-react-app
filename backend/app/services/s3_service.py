import boto3
from typing import Optional
from datetime import datetime, timedelta
from app.config import settings


class S3Service:
    """Service for interacting with AWS S3"""

    def __init__(self):
        self.s3_client = boto3.client('s3', region_name=settings.aws_region)
        self.bucket_name = settings.s3_bucket_name

    def generate_presigned_upload_url(
        self,
        object_key: str,
        content_type: str = "audio/webm",
        expiration: int = 3600
    ) -> str:
        """
        Generate a presigned URL for uploading audio files to S3

        Args:
            object_key: S3 object key (path)
            content_type: MIME type of the file
            expiration: URL expiration time in seconds

        Returns:
            Presigned URL string
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'put_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': object_key,
                    'ContentType': content_type,
                },
                ExpiresIn=expiration
            )
            return url
        except Exception as e:
            raise Exception(f"Error generating presigned URL: {str(e)}")

    def generate_presigned_download_url(
        self,
        object_key: str,
        expiration: int = 3600
    ) -> str:
        """
        Generate a presigned URL for downloading files from S3

        Args:
            object_key: S3 object key (path)
            expiration: URL expiration time in seconds

        Returns:
            Presigned URL string
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': object_key,
                },
                ExpiresIn=expiration
            )
            return url
        except Exception as e:
            raise Exception(f"Error generating download URL: {str(e)}")

    def upload_json(self, object_key: str, data: dict) -> bool:
        """
        Upload JSON data to S3

        Args:
            object_key: S3 object key
            data: Dictionary to upload as JSON

        Returns:
            True if successful
        """
        try:
            import json
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=object_key,
                Body=json.dumps(data),
                ContentType='application/json'
            )
            return True
        except Exception as e:
            raise Exception(f"Error uploading JSON to S3: {str(e)}")

    def get_json(self, object_key: str) -> Optional[dict]:
        """
        Download and parse JSON from S3

        Args:
            object_key: S3 object key

        Returns:
            Parsed JSON as dictionary
        """
        try:
            import json
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=object_key
            )
            content = response['Body'].read().decode('utf-8')
            return json.loads(content)
        except Exception as e:
            print(f"Error getting JSON from S3: {str(e)}")
            return None

    def delete_object(self, object_key: str) -> bool:
        """Delete an object from S3"""
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=object_key
            )
            return True
        except Exception as e:
            raise Exception(f"Error deleting object from S3: {str(e)}")

    def object_exists(self, object_key: str) -> bool:
        """Check if an object exists in S3"""
        try:
            self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=object_key
            )
            return True
        except:
            return False
