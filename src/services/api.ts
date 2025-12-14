import axios from 'axios';
import { EncounterMetadata } from '../types';

// This will be configured with your actual API Gateway endpoint
const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000/api';

export interface EncounterSubmissionResponse {
  encounterId: string;
  uploadUrl: string;
  message: string;
}

/**
 * Submit encounter metadata and get presigned URL for audio upload
 */
export const submitEncounter = async (
  encounterMetadata: EncounterMetadata,
  authToken: string
): Promise<EncounterSubmissionResponse> => {
  try {
    const response = await axios.post(
      `${API_BASE_URL}/encounters`,
      encounterMetadata,
      {
        headers: {
          Authorization: `Bearer ${authToken}`,
          'Content-Type': 'application/json',
        },
      }
    );
    return response.data;
  } catch (error) {
    console.error('Error submitting encounter:', error);
    throw new Error('Failed to submit encounter metadata');
  }
};

/**
 * Upload audio file to S3 using presigned URL
 */
export const uploadAudioToS3 = async (
  presignedUrl: string,
  audioBlob: Blob
): Promise<void> => {
  try {
    await axios.put(presignedUrl, audioBlob, {
      headers: {
        'Content-Type': audioBlob.type,
      },
    });
  } catch (error) {
    console.error('Error uploading audio to S3:', error);
    throw new Error('Failed to upload audio file');
  }
};

/**
 * Complete the encounter submission workflow
 */
export const submitEncounterComplete = async (
  encounterMetadata: EncounterMetadata,
  audioBlob: Blob,
  authToken: string
): Promise<void> => {
  // Step 1: Submit metadata and get presigned URL
  const { uploadUrl } = await submitEncounter(encounterMetadata, authToken);

  // Step 2: Upload audio to S3
  await uploadAudioToS3(uploadUrl, audioBlob);

  console.log('Encounter submitted successfully:', encounterMetadata.encounterId);
};

/**
 * Get encounter details by ID
 */
export const getEncounter = async (
  encounterId: string,
  authToken: string
): Promise<EncounterMetadata> => {
  try {
    const response = await axios.get(
      `${API_BASE_URL}/encounters/${encounterId}`,
      {
        headers: {
          Authorization: `Bearer ${authToken}`,
        },
      }
    );
    return response.data;
  } catch (error) {
    console.error('Error fetching encounter:', error);
    throw new Error('Failed to fetch encounter details');
  }
};

/**
 * Get transcript for an encounter
 */
export const getTranscript = async (
  encounterId: string,
  authToken: string
): Promise<string> => {
  try {
    const response = await axios.get(
      `${API_BASE_URL}/encounters/${encounterId}/transcript`,
      {
        headers: {
          Authorization: `Bearer ${authToken}`,
        },
      }
    );
    return response.data.transcript;
  } catch (error) {
    console.error('Error fetching transcript:', error);
    throw new Error('Failed to fetch transcript');
  }
};

/**
 * Get FHIR bundle for an encounter
 */
export const getFHIRBundle = async (
  encounterId: string,
  authToken: string
): Promise<any> => {
  try {
    const response = await axios.get(
      `${API_BASE_URL}/encounters/${encounterId}/fhir`,
      {
        headers: {
          Authorization: `Bearer ${authToken}`,
        },
      }
    );
    return response.data;
  } catch (error) {
    console.error('Error fetching FHIR bundle:', error);
    throw new Error('Failed to fetch FHIR bundle');
  }
};
