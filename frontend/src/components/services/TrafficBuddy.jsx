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

const TrafficBuddy = () => {
  const [mode, setMode] = useState('image');
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const { showToast } = useToast();
  const { user } = useAuth();
  const { audioMode } = useSettings();

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      showToast('Please select or capture a file', 'error');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const data = await serviceAPI.analyzeTraffic(file);
      setResult(data);
      showToast('Traffic analysis complete!', 'success');
      
      if (user?.username) {
        saveAnalysisToFirestore(user.username, 'traffic', data.analysis, null)
          .then(docId => {
            if (docId) {
              showToast('Data saved to database!', 'success');
            }
          })
          .catch(err => {
            console.error('Error saving to Firestore:', err);
            showToast('Could not save to database', 'warning');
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
  };

  const getTrafficLightClass = (state) => {
    if (state === 'RED') return 'error';
    if (state === 'YELLOW') return 'info';
    return 'success';
  };

  return (
    <div className="service-container">
      <div className="card">
        <h2>
          <i className="fas fa-traffic-light"></i> Traffic Assistant
        </h2>
        <p>Navigate traffic signals and signs safely - position-based detection for colorblind drivers</p>

        <form onSubmit={handleAnalyze}>
          <div className="form-group">
            <label>Analysis Mode</label>
            <select value={mode} onChange={(e) => handleModeChange(e.target.value)}>
              <option value="image">Image Upload</option>
              <option value="video">Video Upload</option>
              <option value="camera">Device Camera (Single Frame - 3s countdown)</option>
              <option value="realtime">Realtime Camera Capture</option>
            </select>
            <small className="form-hint">
              {mode === 'image' && 'Upload a traffic scene image'}
              {mode === 'video' && 'Upload a video of traffic'}
              {mode === 'camera' && 'Capture from your device camera with 3 second countdown'}
              {mode === 'realtime' && 'Continuous capture from your device camera'}
            </small>
          </div>

          {(mode === 'image' || mode === 'video') && (
            <ImageUpload
              onFileSelect={setFile}
              accept={mode === 'image' ? 'image/*' : 'video/*'}
            />
          )}

          {(mode === 'camera' || mode === 'realtime') && (
            <DeviceCameraLive
              onCapture={setFile}
              onVideoCapture={setFile}
              mode={mode === 'camera' ? 'image' : 'video'}
              countdown={mode === 'camera' ? 3 : 0}
            />
          )}

          <button type="submit" className="btn btn-primary btn-block" disabled={loading}>
            <i className="fas fa-car"></i> Analyze Traffic
          </button>
        </form>

        {loading && <Loading message="Analyzing traffic..." />}

        {result && (
          <div className="result-container">
            <h3 className="result-title">Traffic Analysis</h3>
            {result.analysis?.traffic_light && (
              <div className={`result-item toast ${getTrafficLightClass(result.analysis.traffic_light.state)}`}>
                <h4>Traffic Light Detected</h4>
                <p>
                  <strong>State:</strong> {result.analysis.traffic_light.state}
                </p>
                <p>
                  <strong>Action:</strong> {result.analysis.traffic_light.action}
                </p>
                <p>
                  <strong>Position:</strong> {result.analysis.traffic_light.position} light is active
                </p>
                <p>
                  <strong>Confidence:</strong> {(result.analysis.traffic_light.confidence * 100).toFixed(1)}%
                </p>
              </div>
            )}
            {result.analysis?.signs && result.analysis.signs.length > 0 && (
              <div className="result-item">
                <h4>Traffic Signs</h4>
                {result.analysis.signs.map((sign, idx) => (
                  <div key={idx} style={{ marginBottom: '1rem' }}>
                    <strong>{sign.type}</strong>
                    <p>{sign.action}</p>
                  </div>
                ))}
              </div>
            )}
            {result.analysis?.ai_description && (
              <div className="result-item">
                <h4>Driving Guidance</h4>
                <p style={{ fontSize: '1.05rem', lineHeight: '1.6' }}>{result.analysis.ai_description}</p>
              </div>
            )}
            {result.analysis?.audio && (
              <div className="result-item">
                <h4>Audio Guidance</h4>
                <AudioPlayer audioData={result.analysis.audio} autoPlay={audioMode} />
              </div>
            )}
            {result.analysis?.detection_method && (
              <div className="result-item">
                <p>
                  <small>
                    <i className="fas fa-info-circle"></i> Detection method: {result.analysis.detection_method}
                  </small>
                </p>
              </div>
            )}
            {!result.ai_available && (
              <div className="result-item toast info">
                <i className="fas fa-info-circle"></i>
                <span>AI analysis not available. Please drive carefully.</span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default TrafficBuddy;
