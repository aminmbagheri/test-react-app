from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class FHIRResource(BaseModel):
    """Generic FHIR Resource"""
    resourceType: str
    id: Optional[str] = None
    resource: Dict[str, Any]


class FHIRBundle(BaseModel):
    """FHIR Bundle containing multiple resources"""
    resourceType: str = "Bundle"
    type: str = "transaction"
    entry: List[Dict[str, Any]] = []


class FHIREncounter(BaseModel):
    """FHIR Encounter resource"""
    resourceType: str = "Encounter"
    id: str
    status: str
    class_: Dict[str, Any]
    subject: Dict[str, str]
    participant: List[Dict[str, Any]]
    period: Dict[str, str]
    location: Optional[List[Dict[str, Any]]] = None


class FHIRCondition(BaseModel):
    """FHIR Condition resource (diagnosis)"""
    resourceType: str = "Condition"
    id: str
    clinicalStatus: Dict[str, Any]
    verificationStatus: Dict[str, Any]
    code: Dict[str, Any]
    subject: Dict[str, str]
    encounter: Dict[str, str]


class FHIRMedicationRequest(BaseModel):
    """FHIR MedicationRequest resource"""
    resourceType: str = "MedicationRequest"
    id: str
    status: str
    intent: str
    medicationCodeableConcept: Dict[str, Any]
    subject: Dict[str, str]
    encounter: Dict[str, str]


class FHIRProcedure(BaseModel):
    """FHIR Procedure resource"""
    resourceType: str = "Procedure"
    id: str
    status: str
    code: Dict[str, Any]
    subject: Dict[str, str]
    encounter: Dict[str, str]
    performedDateTime: Optional[str] = None
