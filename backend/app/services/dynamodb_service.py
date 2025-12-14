import boto3
from typing import Optional, Dict, Any, List
from datetime import datetime
from decimal import Decimal
from app.config import settings
from app.models.encounter import Encounter


class DynamoDBService:
    """Service for interacting with DynamoDB"""

    def __init__(self):
        self.dynamodb = boto3.resource('dynamodb', region_name=settings.aws_region)
        self.encounters_table = self.dynamodb.Table(settings.dynamodb_encounters_table)
        self.patients_table = self.dynamodb.Table(settings.dynamodb_patients_table)
        self.providers_table = self.dynamodb.Table(settings.dynamodb_providers_table)

    def _convert_floats_to_decimal(self, obj: Any) -> Any:
        """Convert float values to Decimal for DynamoDB"""
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, dict):
            return {k: self._convert_floats_to_decimal(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_floats_to_decimal(item) for item in obj]
        return obj

    def _convert_decimal_to_float(self, obj: Any) -> Any:
        """Convert Decimal values to float for JSON serialization"""
        if isinstance(obj, Decimal):
            return float(obj)
        elif isinstance(obj, dict):
            return {k: self._convert_decimal_to_float(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_decimal_to_float(item) for item in obj]
        return obj

    def create_encounter(self, encounter: Encounter) -> bool:
        """
        Create a new encounter in DynamoDB

        Args:
            encounter: Encounter object to create

        Returns:
            True if successful
        """
        try:
            item = encounter.model_dump()
            item['createdAt'] = datetime.utcnow().isoformat()
            item['updatedAt'] = datetime.utcnow().isoformat()

            # Convert floats to Decimal
            item = self._convert_floats_to_decimal(item)

            self.encounters_table.put_item(Item=item)
            return True
        except Exception as e:
            raise Exception(f"Error creating encounter in DynamoDB: {str(e)}")

    def get_encounter(self, encounter_id: str) -> Optional[Dict[str, Any]]:
        """
        Get an encounter by ID

        Args:
            encounter_id: The encounter ID

        Returns:
            Encounter data as dictionary or None
        """
        try:
            response = self.encounters_table.get_item(
                Key={'encounterId': encounter_id}
            )
            item = response.get('Item')
            if item:
                return self._convert_decimal_to_float(item)
            return None
        except Exception as e:
            raise Exception(f"Error getting encounter from DynamoDB: {str(e)}")

    def update_encounter(
        self,
        encounter_id: str,
        updates: Dict[str, Any]
    ) -> bool:
        """
        Update an encounter

        Args:
            encounter_id: The encounter ID
            updates: Dictionary of fields to update

        Returns:
            True if successful
        """
        try:
            updates['updatedAt'] = datetime.utcnow().isoformat()
            updates = self._convert_floats_to_decimal(updates)

            # Build update expression
            update_expr = "SET " + ", ".join([f"#{k} = :{k}" for k in updates.keys()])
            expr_attr_names = {f"#{k}": k for k in updates.keys()}
            expr_attr_values = {f":{k}": v for k, v in updates.items()}

            self.encounters_table.update_item(
                Key={'encounterId': encounter_id},
                UpdateExpression=update_expr,
                ExpressionAttributeNames=expr_attr_names,
                ExpressionAttributeValues=expr_attr_values
            )
            return True
        except Exception as e:
            raise Exception(f"Error updating encounter in DynamoDB: {str(e)}")

    def list_encounters_by_provider(
        self,
        provider_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        List encounters for a specific provider

        Args:
            provider_id: The provider ID
            limit: Maximum number of results

        Returns:
            List of encounter dictionaries
        """
        try:
            # This assumes a GSI on providerId
            response = self.encounters_table.scan(
                FilterExpression='providerId = :pid',
                ExpressionAttributeValues={':pid': provider_id},
                Limit=limit
            )
            items = response.get('Items', [])
            return [self._convert_decimal_to_float(item) for item in items]
        except Exception as e:
            raise Exception(f"Error listing encounters from DynamoDB: {str(e)}")

    def list_encounters_by_patient(
        self,
        patient_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        List encounters for a specific patient

        Args:
            patient_id: The patient ID
            limit: Maximum number of results

        Returns:
            List of encounter dictionaries
        """
        try:
            response = self.encounters_table.scan(
                FilterExpression='patientId = :pid',
                ExpressionAttributeValues={':pid': patient_id},
                Limit=limit
            )
            items = response.get('Items', [])
            return [self._convert_decimal_to_float(item) for item in items]
        except Exception as e:
            raise Exception(f"Error listing patient encounters from DynamoDB: {str(e)}")

    def delete_encounter(self, encounter_id: str) -> bool:
        """Delete an encounter"""
        try:
            self.encounters_table.delete_item(
                Key={'encounterId': encounter_id}
            )
            return True
        except Exception as e:
            raise Exception(f"Error deleting encounter from DynamoDB: {str(e)}")
