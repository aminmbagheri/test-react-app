import boto3
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.config import settings
from app.models.fhir import FHIRBundle


class FHIRService:
    """Service for extracting FHIR data from medical transcripts using AWS Comprehend Medical"""

    def __init__(self):
        self.comprehend_medical = boto3.client(
            'comprehendmedical',
            region_name=settings.aws_region
        )

    def detect_entities(self, text: str) -> Dict[str, Any]:
        """
        Detect medical entities in text using Comprehend Medical

        Args:
            text: Medical transcript text

        Returns:
            Dictionary of detected entities
        """
        try:
            response = self.comprehend_medical.detect_entities_v2(Text=text)
            return response
        except Exception as e:
            raise Exception(f"Error detecting medical entities: {str(e)}")

    def detect_phi(self, text: str) -> Dict[str, Any]:
        """
        Detect Protected Health Information (PHI) in text

        Args:
            text: Text to analyze

        Returns:
            Dictionary of detected PHI
        """
        try:
            response = self.comprehend_medical.detect_phi(Text=text)
            return response
        except Exception as e:
            raise Exception(f"Error detecting PHI: {str(e)}")

    def extract_medical_concepts(self, text: str) -> Dict[str, List[Any]]:
        """
        Extract and categorize medical concepts from text

        Args:
            text: Medical transcript text

        Returns:
            Dictionary with categorized medical concepts
        """
        entities_response = self.detect_entities(text)
        entities = entities_response.get('Entities', [])

        # Categorize entities
        categorized = {
            'medications': [],
            'conditions': [],
            'procedures': [],
            'anatomy': [],
            'test_treatments_procedures': [],
            'protected_health_information': []
        }

        for entity in entities:
            category = entity.get('Category', '')
            entity_data = {
                'text': entity.get('Text'),
                'type': entity.get('Type'),
                'score': entity.get('Score'),
                'traits': entity.get('Traits', []),
                'attributes': entity.get('Attributes', [])
            }

            if category == 'MEDICATION':
                categorized['medications'].append(entity_data)
            elif category == 'MEDICAL_CONDITION':
                categorized['conditions'].append(entity_data)
            elif category == 'TEST_TREATMENT_PROCEDURE':
                categorized['procedures'].append(entity_data)
            elif category == 'ANATOMY':
                categorized['anatomy'].append(entity_data)
            elif category == 'PROTECTED_HEALTH_INFORMATION':
                categorized['protected_health_information'].append(entity_data)

        return categorized

    def create_fhir_encounter(
        self,
        encounter_id: str,
        patient_id: str,
        provider_id: str,
        timestamp: str,
        duration: int,
        location: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Create a FHIR Encounter resource

        Args:
            encounter_id: Unique encounter ID
            patient_id: Patient ID
            provider_id: Provider ID
            timestamp: Encounter timestamp
            duration: Duration in seconds
            location: Geolocation data

        Returns:
            FHIR Encounter resource
        """
        encounter = {
            "resourceType": "Encounter",
            "id": encounter_id,
            "status": "finished",
            "class": {
                "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                "code": "AMB",
                "display": "ambulatory"
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "participant": [
                {
                    "individual": {
                        "reference": f"Practitioner/{provider_id}"
                    }
                }
            ],
            "period": {
                "start": timestamp,
                "end": self._add_seconds_to_iso(timestamp, duration)
            }
        }

        if location:
            encounter["location"] = [{
                "location": {
                    "display": f"Location: {location.get('latitude')}, {location.get('longitude')}"
                }
            }]

        return encounter

    def create_fhir_condition(
        self,
        condition_id: str,
        patient_id: str,
        encounter_id: str,
        condition_text: str,
        condition_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a FHIR Condition resource from detected medical condition

        Args:
            condition_id: Unique condition ID
            patient_id: Patient ID
            encounter_id: Associated encounter ID
            condition_text: Condition description
            condition_code: Optional SNOMED CT or ICD-10 code

        Returns:
            FHIR Condition resource
        """
        condition = {
            "resourceType": "Condition",
            "id": condition_id,
            "clinicalStatus": {
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                    "code": "active"
                }]
            },
            "verificationStatus": {
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                    "code": "confirmed"
                }]
            },
            "code": {
                "text": condition_text
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "encounter": {
                "reference": f"Encounter/{encounter_id}"
            }
        }

        if condition_code:
            condition["code"]["coding"] = [{
                "system": "http://snomed.info/sct",
                "code": condition_code
            }]

        return condition

    def create_fhir_medication_request(
        self,
        medication_id: str,
        patient_id: str,
        encounter_id: str,
        medication_text: str,
        dosage: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a FHIR MedicationRequest resource

        Args:
            medication_id: Unique medication request ID
            patient_id: Patient ID
            encounter_id: Associated encounter ID
            medication_text: Medication description
            dosage: Optional dosage information

        Returns:
            FHIR MedicationRequest resource
        """
        medication_request = {
            "resourceType": "MedicationRequest",
            "id": medication_id,
            "status": "active",
            "intent": "order",
            "medicationCodeableConcept": {
                "text": medication_text
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "encounter": {
                "reference": f"Encounter/{encounter_id}"
            }
        }

        if dosage:
            medication_request["dosageInstruction"] = [{
                "text": dosage
            }]

        return medication_request

    def create_fhir_procedure(
        self,
        procedure_id: str,
        patient_id: str,
        encounter_id: str,
        procedure_text: str,
        performed_datetime: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a FHIR Procedure resource

        Args:
            procedure_id: Unique procedure ID
            patient_id: Patient ID
            encounter_id: Associated encounter ID
            procedure_text: Procedure description
            performed_datetime: When the procedure was performed

        Returns:
            FHIR Procedure resource
        """
        procedure = {
            "resourceType": "Procedure",
            "id": procedure_id,
            "status": "completed",
            "code": {
                "text": procedure_text
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "encounter": {
                "reference": f"Encounter/{encounter_id}"
            }
        }

        if performed_datetime:
            procedure["performedDateTime"] = performed_datetime

        return procedure

    def transcript_to_fhir_bundle(
        self,
        transcript: str,
        encounter_id: str,
        patient_id: str,
        provider_id: str,
        timestamp: str,
        duration: int,
        location: Optional[Dict[str, float]] = None
    ) -> FHIRBundle:
        """
        Convert a medical transcript to a FHIR Bundle

        Args:
            transcript: Medical transcript text
            encounter_id: Encounter ID
            patient_id: Patient ID
            provider_id: Provider ID
            timestamp: Encounter timestamp
            duration: Encounter duration
            location: Geolocation

        Returns:
            FHIR Bundle containing all extracted resources
        """
        # Extract medical concepts
        concepts = self.extract_medical_concepts(transcript)

        # Create bundle entries
        entries = []

        # Add Encounter resource
        encounter = self.create_fhir_encounter(
            encounter_id, patient_id, provider_id, timestamp, duration, location
        )
        entries.append({"resource": encounter})

        # Add Condition resources
        for idx, condition in enumerate(concepts['conditions']):
            if condition['score'] > 0.5:  # Only include high-confidence entities
                condition_resource = self.create_fhir_condition(
                    f"{encounter_id}-condition-{idx}",
                    patient_id,
                    encounter_id,
                    condition['text']
                )
                entries.append({"resource": condition_resource})

        # Add MedicationRequest resources
        for idx, medication in enumerate(concepts['medications']):
            if medication['score'] > 0.5:
                med_resource = self.create_fhir_medication_request(
                    f"{encounter_id}-medication-{idx}",
                    patient_id,
                    encounter_id,
                    medication['text']
                )
                entries.append({"resource": med_resource})

        # Add Procedure resources
        for idx, procedure in enumerate(concepts['procedures']):
            if procedure['score'] > 0.5:
                proc_resource = self.create_fhir_procedure(
                    f"{encounter_id}-procedure-{idx}",
                    patient_id,
                    encounter_id,
                    procedure['text'],
                    timestamp
                )
                entries.append({"resource": proc_resource})

        # Create FHIR Bundle
        bundle = FHIRBundle(entry=entries)
        return bundle

    def _add_seconds_to_iso(self, iso_timestamp: str, seconds: int) -> str:
        """Helper to add seconds to ISO timestamp"""
        from datetime import datetime, timedelta
        dt = datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
        dt = dt + timedelta(seconds=seconds)
        return dt.isoformat()
