import React from 'react';
import './App.css';
import { Amplify } from 'aws-amplify';
import { Authenticator } from '@aws-amplify/ui-react';
import '@aws-amplify/ui-react/styles.css';
import awsExports from './aws-exports';
import EncounterRecorder from './components/EncounterRecorder';
import { EncounterMetadata } from './types';
// import { submitEncounterComplete } from './services/api'; // Uncomment when backend is deployed

Amplify.configure(awsExports);

function App() {
  const handleEncounterSubmit = async (
    encounterMetadata: EncounterMetadata,
    audioBlob: Blob
  ): Promise<void> => {
    console.log('Encounter metadata:', encounterMetadata);
    console.log('Audio blob size:', audioBlob.size, 'bytes');

    // For now, we'll simulate the API call
    // Once the backend is deployed, this will make actual API calls
    try {
      // Uncomment this when backend is ready:
      // const authToken = 'your-auth-token-here'; // Get from Cognito
      // await submitEncounterComplete(encounterMetadata, audioBlob, authToken);

      // Temporary: Just log for now
      console.log('Encounter would be submitted to backend');
      console.log('Audio file size:', (audioBlob.size / 1024 / 1024).toFixed(2), 'MB');

      // Simulate API delay
      await new Promise((resolve) => setTimeout(resolve, 2000));
    } catch (error) {
      console.error('Error submitting encounter:', error);
      throw error;
    }
  };

  return (
    <div className="App">
      <Authenticator>
        {({ signOut, user }) => (
          <main>
            <div className="app-header">
              <h1>Healthcare Audio Transcription System</h1>
              <div className="user-info">
                <span>Logged in as: {user?.signInDetails?.loginId || 'User'}</span>
                <button onClick={signOut} className="sign-out-button">
                  Sign Out
                </button>
              </div>
            </div>

            <div className="app-content">
              <EncounterRecorder
                providerId={user?.userId || 'unknown'}
                providerName={user?.signInDetails?.loginId || 'Provider'}
                onEncounterSubmit={handleEncounterSubmit}
              />
            </div>

            <footer className="app-footer">
              <p>HIPAA Compliant Healthcare Recording System</p>
              <p style={{ fontSize: '12px', color: '#666' }}>
                All recordings are encrypted and securely stored
              </p>
            </footer>
          </main>
        )}
      </Authenticator>
    </div>
  );
}

export default App;
