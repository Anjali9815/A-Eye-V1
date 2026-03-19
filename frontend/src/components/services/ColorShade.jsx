import { useState } from 'react';
import { serviceAPI } from '../../services/api';
import { saveAnalysisToFirestore } from '../../services/firestoreService';
import { useToast } from '../../contexts/ToastContext';
import { useAuth } from '../../contexts/AuthContext';
import { useSettings } from '../../contexts/SettingsContext';
import Loading from '../common/Loading';
import ImageUpload from '../common/ImageUpload';
import DeviceCameraLive from '../common/DeviceCameraLive';
import AudioPlayer from '../common/AudioPlayer';
import './Service.css';

const ColorShade = () => {
  const [mode, setMode] = useState('upload');
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [simulationResult, setSimulationResult] = useState(null);
  const [simulating, setSimulating] = useState(false);
  const { showToast } = useToast();
  const { user } = useAuth();
  const { audioMode } = useSettings();
  const cvdType = user?.cvd_type || 'normal';

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      showToast('Please select or capture an image', 'error');
      return;
    }

    setLoading(true);
    setResult(null);
    setSimulationResult(null);

    try {
      const data = await serviceAPI.analyzeColor(file);
      setResult(data);
      showToast('Color analysis complete!', 'success');
      
      // Save to Firestore
      if (user?.username) {
        console.log('📝 Saving ColorShade analysis to Firestore for user:', user.username);
        saveAnalysisToFirestore(user.username, 'colorshade', data.analysis, null)
          .then(docId => {
            if (docId) {
              console.log('✓ ColorShade analysis saved to Firestore:', docId);
              showToast('✓ Data saved to database!', 'success');
            } else {
              console.warn('⚠ Firestore returned null docId');
            }
          })
          .catch(err => {
            console.error('Error saving ColorShade to Firestore:', err);
            showToast('⚠ Could not save to database', 'warning');
          });
      }
    } catch (error) {
      showToast(error.response?.data?.detail || 'Analysis failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleModeChange = (newMode) => {
    setMode(newMode);
    setFile(null);
    setResult(null);
    setSimulationResult(null);
  };

  const handleDeviceCameraCapture = (capturedFile) => {
    setFile(capturedFile);
  };

  const handleSimulate = async () => {
    if (!file) {
      showToast('Please select an image', 'error');
      return;
    }

    setSimulating(true);
    setSimulationResult(null);

    try {
      const data = await serviceAPI.simulateColorblind(file, cvdType);
      setSimulationResult(data);
    } catch (error) {
      showToast(error.response?.data?.detail || 'Simulation failed', 'error');
    } finally {
      setSimulating(false);
    }
  };

  return (
    <div className="service-container">
      <div className="card">
        <h2>
          <i className="fas fa-palette"></i> Color Assistant
        </h2>
        <p>Identify colors and see colorblind simulations</p>

        <form onSubmit={handleAnalyze}>
          <div className="form-group">
            <label>Analysis Mode</label>
            <select value={mode} onChange={(e) => handleModeChange(e.target.value)}>
              <option value="upload">Image Upload</option>
              <option value="camera">Device Camera (Single Frame)</option>
            </select>
            <small className="form-hint">
              {mode === 'upload' && 'Upload an image to analyze colors'}
              {mode === 'camera' && 'Capture from your device camera (3 second countdown)'}
            </small>
          </div>

          {mode === 'upload' && (
            <>
              {!file ? (
                <ImageUpload onFileSelect={setFile} />
              ) : (
                <div style={{
                  padding: '2rem',
                  border: '2px dashed var(--border-color)',
                  borderRadius: '8px',
                  background: 'var(--light-bg)',
                  textAlign: 'center'
                }}>
                  <img 
                    src={URL.createObjectURL(file)} 
                    alt="Preview" 
                    style={{ 
                      maxWidth: '100%', 
                      maxHeight: '300px', 
                      borderRadius: '8px',
                      boxShadow: '0 2px 8px rgba(0,0,0,0.1)'
                    }} 
                  />
                  <div style={{ marginTop: '1rem', display: 'flex', gap: '10px', justifyContent: 'center' }}>
                    <button 
                      type="button" 
                      onClick={() => setFile(null)} 
                      className="btn btn-outline"
                      style={{ padding: '0.5rem 1rem' }}
                    >
                      <i className="fas fa-times"></i> Remove
                    </button>
                  </div>
                </div>
              )}
            </>
          )}

          {mode === 'camera' && (
            <DeviceCameraLive
              onCapture={handleDeviceCameraCapture}
              mode="image"
              countdown={3}
            />
          )}

          <button type="submit" className="btn btn-primary btn-block" disabled={loading}>
            <i className="fas fa-search"></i> Analyze Colors
          </button>
        </form>

        <div style={{ marginTop: '1.5rem', paddingTop: '1.5rem', borderTop: '2px solid var(--border-color)' }}>
          <h3>Colorblind Simulation</h3>
          <div className="info-box" style={{ marginBottom: '1rem' }}>
            <i className="fas fa-info-circle"></i>
            <p>
              Using your profile setting: <strong>{cvdType}</strong>. 
              To change, visit your <a href="/profile" style={{ color: 'inherit', textDecoration: 'underline' }}>profile page</a>.
            </p>
          </div>
          <button
            type="button"
            className="btn btn-outline btn-block"
            onClick={handleSimulate}
            disabled={simulating || !file}
          >
            <i className="fas fa-eye"></i> Simulate Colorblind View
          </button>
        </div>

        {loading && <Loading message="Analyzing colors..." />}
        {simulating && <Loading message="Simulating colorblind view..." />}

        {result && (
          <div className="result-container">
            <h3 className="result-title">Color Analysis</h3>
            {result.analysis?.ai_description && (
              <div className="result-item">
                <h4>Color Description</h4>
                <p style={{ fontSize: '1.1rem', lineHeight: '1.6' }}>{result.analysis.ai_description}</p>
              </div>
            )}
            
            {/* Audio playback if available */}
            {result.analysis?.audio && (
              <div className="result-item">
                <AudioPlayer
                  audioData={result.analysis.audio}
                  autoPlay={audioMode}
                />
              </div>
            )}
            
            {result.cvd_type_used && (
              <div className="result-item">
                <p>
                  <strong>Your CVD Type:</strong> {result.cvd_type_used}
                </p>
              </div>
            )}
          </div>
        )}

        {simulationResult && (
          <div className="result-container">
            <h3 className="result-title">Colorblind Simulation ({simulationResult.cvd_type})</h3>
            <div className="result-item">
              <h4>Original vs Simulated</h4>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '1rem' }}>
                <div>
                  <h5>Original</h5>
                  <img
                    src={`data:image/jpeg;base64,${simulationResult.original_base64}`}
                    alt="Original"
                    style={{ width: '100%', borderRadius: '8px' }}
                  />
                </div>
                <div>
                  <h5>Simulated ({simulationResult.cvd_type})</h5>
                  <img
                    src={`data:image/jpeg;base64,${simulationResult.simulated_base64}`}
                    alt="Simulated"
                    style={{ width: '100%', borderRadius: '8px' }}
                  />
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ColorShade;

