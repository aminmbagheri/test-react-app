// Type definitions for the healthcare audio transcription app

export interface Geolocation {
  latitude: number;
  longitude: number;
  accuracy?: number;
}

export interface EncounterMetadata {
  encounterId: string;
  providerId: string;
  providerName?: string;
  patientId: string;
  timestamp: string;
  duration: number; // in seconds
  geolocation: Geolocation;
  status: 'recording' | 'processing' | 'completed' | 'failed';
  audioS3Key?: string;
  transcriptS3Key?: string;
  fhirBundleS3Key?: string;
}

export interface AudioRecorderState {
  isRecording: boolean;
  isPaused: boolean;
  audioBlob: Blob | null;
  duration: number;
  audioUrl: string | null;
}

export interface Patient {
  patientId: string;
  name?: string;
  dob?: string;
  mrn?: string;
}

export interface Provider {
  providerId: string;
  name: string;
  role: 'doctor' | 'nurse' | 'admin';
  specialty?: string;
  facilityId?: string;
}

export interface FHIRBundle {
  resourceType: 'Bundle';
  type: 'transaction';
  entry: FHIRResource[];
}

export interface FHIRResource {
  resource: {
    resourceType: string;
    [key: string]: any;
  };
}

export interface TranscriptData {
  encounterId: string;
  transcript: string;
  confidence: number;
  segments?: TranscriptSegment[];
}

export interface TranscriptSegment {
  text: string;
  startTime: number;
  endTime: number;
  confidence: number;
}
