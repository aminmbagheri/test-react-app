import React, { useState, useRef, useEffect } from 'react';
import { AudioRecorderState } from '../types';

interface AudioRecorderProps {
  onRecordingComplete: (audioBlob: Blob, duration: number) => void;
  onRecordingStart?: () => void;
  onRecordingStop?: () => void;
}

const AudioRecorder: React.FC<AudioRecorderProps> = ({
  onRecordingComplete,
  onRecordingStart,
  onRecordingStop,
}) => {
  const [recorderState, setRecorderState] = useState<AudioRecorderState>({
    isRecording: false,
    isPaused: false,
    audioBlob: null,
    duration: 0,
    audioUrl: null,
  });

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const startTimeRef = useRef<number>(0);
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    return () => {
      // Cleanup on unmount
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
      if (recorderState.audioUrl) {
        URL.revokeObjectURL(recorderState.audioUrl);
      }
    };
  }, [recorderState.audioUrl]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

      // Use webm format with opus codec for better compatibility
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm';

      const mediaRecorder = new MediaRecorder(stream, {
        mimeType,
        audioBitsPerSecond: 128000,
      });

      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: mimeType });
        const audioUrl = URL.createObjectURL(audioBlob);
        const duration = Math.floor((Date.now() - startTimeRef.current) / 1000);

        setRecorderState((prev) => ({
          ...prev,
          isRecording: false,
          audioBlob,
          audioUrl,
          duration,
        }));

        // Stop all tracks
        stream.getTracks().forEach((track) => track.stop());

        // Notify parent component
        onRecordingComplete(audioBlob, duration);
        if (onRecordingStop) onRecordingStop();
      };

      mediaRecorderRef.current = mediaRecorder;
      startTimeRef.current = Date.now();
      mediaRecorder.start(1000); // Collect data every second

      setRecorderState((prev) => ({
        ...prev,
        isRecording: true,
        duration: 0,
      }));

      // Start timer
      timerRef.current = setInterval(() => {
        const elapsed = Math.floor((Date.now() - startTimeRef.current) / 1000);
        setRecorderState((prev) => ({ ...prev, duration: elapsed }));
      }, 1000);

      if (onRecordingStart) onRecordingStart();
    } catch (error) {
      console.error('Error accessing microphone:', error);
      alert('Could not access microphone. Please ensure microphone permissions are granted.');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && recorderState.isRecording) {
      mediaRecorderRef.current.stop();
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    }
  };

  const formatDuration = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div style={styles.container}>
      <div style={styles.controls}>
        {!recorderState.isRecording ? (
          <button onClick={startRecording} style={styles.recordButton}>
            🎤 Start Recording
          </button>
        ) : (
          <button onClick={stopRecording} style={styles.stopButton}>
            ⏹️ Stop Recording
          </button>
        )}
      </div>

      <div style={styles.status}>
        {recorderState.isRecording && (
          <div style={styles.recordingIndicator}>
            <span style={styles.recordingDot}>●</span>
            <span>Recording: {formatDuration(recorderState.duration)}</span>
          </div>
        )}
        {recorderState.audioUrl && !recorderState.isRecording && (
          <div style={styles.playbackContainer}>
            <p>Recording completed: {formatDuration(recorderState.duration)}</p>
            <audio src={recorderState.audioUrl} controls style={styles.audioPlayer} />
          </div>
        )}
      </div>
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  container: {
    padding: '20px',
    backgroundColor: '#f5f5f5',
    borderRadius: '8px',
    marginTop: '20px',
  },
  controls: {
    display: 'flex',
    justifyContent: 'center',
    marginBottom: '20px',
  },
  recordButton: {
    backgroundColor: '#4CAF50',
    color: 'white',
    border: 'none',
    padding: '15px 32px',
    fontSize: '16px',
    borderRadius: '8px',
    cursor: 'pointer',
    fontWeight: 'bold',
    transition: 'background-color 0.3s',
  },
  stopButton: {
    backgroundColor: '#f44336',
    color: 'white',
    border: 'none',
    padding: '15px 32px',
    fontSize: '16px',
    borderRadius: '8px',
    cursor: 'pointer',
    fontWeight: 'bold',
    transition: 'background-color 0.3s',
  },
  status: {
    textAlign: 'center',
  },
  recordingIndicator: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '10px',
    fontSize: '18px',
    fontWeight: 'bold',
  },
  recordingDot: {
    color: '#f44336',
    fontSize: '24px',
    animation: 'blink 1s infinite',
  },
  playbackContainer: {
    marginTop: '20px',
  },
  audioPlayer: {
    width: '100%',
    maxWidth: '500px',
    marginTop: '10px',
  },
};

export default AudioRecorder;
