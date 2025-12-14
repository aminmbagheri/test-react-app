from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Geolocation(BaseModel):
    latitude: float
    longitude: float
    accuracy: Optional[float] = None


class EncounterCreate(BaseModel):
    """Model for creating a new encounter"""
    patientId: str = Field(..., min_length=1)
    timestamp: str
    duration: int = Field(..., ge=0)
    geolocation: Geolocation


class Encounter(BaseModel):
    """Full encounter model"""
    encounterId: str
    providerId: str
    providerName: Optional[str] = None
    patientId: str
    timestamp: str
    duration: int
    geolocation: Geolocation
    status: str = Field(default="processing")
    audioS3Key: Optional[str] = None
    transcriptS3Key: Optional[str] = None
    fhirBundleS3Key: Optional[str] = None
    createdAt: Optional[datetime] = None
    updatedAt: Optional[datetime] = None


class EncounterResponse(BaseModel):
    """Response model for encounter creation"""
    encounterId: str
    uploadUrl: str
    message: str = "Encounter created successfully"


class TranscriptResponse(BaseModel):
    """Response model for transcript"""
    encounterId: str
    transcript: str
    confidence: Optional[float] = None
    status: str
