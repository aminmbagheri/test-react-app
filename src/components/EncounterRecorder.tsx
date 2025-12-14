import React, { useState, useEffect } from 'react';
import { v4 as uuidv4 } from 'uuid';
import PatientForm from './PatientForm';
import AudioRecorder from './AudioRecorder';
import { EncounterMetadata, Geolocation } from '../types';

interface EncounterRecorderProps {
  providerId: string;
  providerName: string;
  onEncounterSubmit: (encounter: EncounterMetadata, audioBlob: Blob) => Promise<void>;
}

const EncounterRecorder: React.FC<EncounterRecorderProps> = ({
  providerId,
  providerName,
  onEncounterSubmit,
}) => {
  const [patientId, setPatientId] = useState<string | null>(null);
  const [encounterId, setEncounterId] = useState<string | null>(null);
  const [geolocation, setGeolocation] = useState<Geolocation | null>(null);
  const [startTime, setStartTime] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Get geolocation on component mount
  useEffect(() => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setGeolocation({
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
            accuracy: position.coords.accuracy,
          });
        },
        (error) => {
          console.error('Error getting geolocation:', error);
          // Set a default location or show error
          setGeolocation({
            latitude: 0,
            longitude: 0,
          });
        }
      );
    }
  }, []);

  const handlePatientSubmit = (submittedPatientId: string) => {
    setPatientId(submittedPatientId);
    setEncounterId(uuidv4());
    setStartTime(new Date().toISOString());
    setError(null);
    setSuccess(null);
  };

  const handleRecordingComplete = async (audioBlob: Blob, duration: number) => {
    if (!patientId || !encounterId || !startTime || !geolocation) {
      setError('Missing required encounter data');
      return;
    }

    const encounterMetadata: EncounterMetadata = {
      encounterId,
      providerId,
      providerName,
      patientId,
      timestamp: startTime,
      duration,
      geolocation,
      status: 'processing',
    };

    setIsSubmitting(true);
    setError(null);

    try {
      await onEncounterSubmit(encounterMetadata, audioBlob);
      setSuccess('Encounter submitted successfully!');

      // Reset for next encounter
      setTimeout(() => {
        setPatientId(null);
        setEncounterId(null);
        setStartTime(null);
        setSuccess(null);
      }, 3000);
    } catch (err) {
      console.error('Error submitting encounter:', err);
      setError(err instanceof Error ? err.message : 'Failed to submit encounter');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>Patient Encounter Recording</h1>
        <div style={styles.providerInfo}>
          <p>Provider: {providerName}</p>
          {geolocation && (
            <p style={styles.locationInfo}>
              📍 Location: {geolocation.latitude.toFixed(4)}, {geolocation.longitude.toFixed(4)}
            </p>
          )}
        </div>
      </div>

      {!patientId ? (
        <PatientForm onSubmit={handlePatientSubmit} />
      ) : (
        <div style={styles.encounterContainer}>
          <div style={styles.encounterInfo}>
            <h2 style={styles.sectionTitle}>Active Encounter</h2>
            <div style={styles.infoGrid}>
              <div style={styles.infoItem}>
                <strong>Patient ID:</strong> {patientId}
              </div>
              <div style={styles.infoItem}>
                <strong>Encounter ID:</strong> {encounterId}
              </div>
              <div style={styles.infoItem}>
                <strong>Start Time:</strong> {new Date(startTime!).toLocaleString()}
              </div>
            </div>
          </div>

          <AudioRecorder
            onRecordingComplete={handleRecordingComplete}
            onRecordingStart={() => console.log('Recording started')}
            onRecordingStop={() => console.log('Recording stopped')}
          />

          {isSubmitting && (
            <div style={styles.statusMessage}>
              <p>Submitting encounter...</p>
            </div>
          )}

          {error && (
            <div style={{ ...styles.statusMessage, backgroundColor: '#ffebee', color: '#c62828' }}>
              <p>Error: {error}</p>
            </div>
          )}

          {success && (
            <div style={{ ...styles.statusMessage, backgroundColor: '#e8f5e9', color: '#2e7d32' }}>
              <p>{success}</p>
            </div>
          )}

          <button
            onClick={() => {
              setPatientId(null);
              setEncounterId(null);
              setStartTime(null);
              setError(null);
              setSuccess(null);
            }}
            style={styles.cancelButton}
            disabled={isSubmitting}
          >
            Cancel Encounter
          </button>
        </div>
      )}
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  container: {
    maxWidth: '800px',
    margin: '0 auto',
    padding: '20px',
  },
  header: {
    marginBottom: '30px',
    textAlign: 'center',
  },
  title: {
    color: '#1976d2',
    marginBottom: '10px',
  },
  providerInfo: {
    color: '#666',
    fontSize: '14px',
  },
  locationInfo: {
    fontSize: '12px',
    color: '#888',
  },
  encounterContainer: {
    backgroundColor: 'white',
    padding: '24px',
    borderRadius: '8px',
    boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
  },
  encounterInfo: {
    marginBottom: '20px',
    paddingBottom: '20px',
    borderBottom: '2px solid #e0e0e0',
  },
  sectionTitle: {
    color: '#333',
    marginBottom: '16px',
  },
  infoGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
    gap: '12px',
  },
  infoItem: {
    padding: '12px',
    backgroundColor: '#f5f5f5',
    borderRadius: '4px',
  },
  statusMessage: {
    marginTop: '20px',
    padding: '16px',
    borderRadius: '4px',
    backgroundColor: '#e3f2fd',
    color: '#1565c0',
    textAlign: 'center',
  },
  cancelButton: {
    marginTop: '20px',
    backgroundColor: '#757575',
    color: 'white',
    border: 'none',
    padding: '12px 24px',
    fontSize: '16px',
    borderRadius: '4px',
    cursor: 'pointer',
    width: '100%',
  },
};

export default EncounterRecorder;
