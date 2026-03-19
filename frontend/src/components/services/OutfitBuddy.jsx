import { useState } from 'react';
import { serviceAPI } from '../../services/api';
// TODO: Uncomment when upgrading Firebase plan for Cloud Storage
// import { uploadFileToFirebase } from '../../services/firebaseStorage';
import { saveAnalysisToFirestore } from '../../services/firestoreService';
import { useToast } from '../../contexts/ToastContext';
import { useSettings } from '../../contexts/SettingsContext';
import { useAuth } from '../../contexts/AuthContext';
import Loading from '../common/Loading';
import ImageUpload from '../common/ImageUpload';
import CameraPreview from '../common/CameraPreview';
import DeviceCameraLive from '../common/DeviceCameraLive';
import AudioPlayer from '../common/AudioPlayer';
import './Service.css';

const OutfitBuddy = () => {
  const [mode, setMode] = useState('image');
  const [file, setFile] = useState(null);
  const [city, setCity] = useState('New York');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [showCamera, setShowCamera] = useState(false);
  
  // Realtime mode parameters
  const [durationSeconds, setDurationSeconds] = useState(10);
  const [intervalSeconds, setIntervalSeconds] = useState(5);
  
  // Video mode parameters
  const [maxSamples, setMaxSamples] = useState(5);
  const [sampleEveryNFrames, setSampleEveryNFrames] = useState(30);
  
  const { showToast } = useToast();
  const { audioMode } = useSettings();
  const { user } = useAuth();

  const handleAnalyze = async (e) => {
    e.preventDefault();
    
    // Validate file requirement
    if (!file) {
      showToast('Please select or capture a file', 'error');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      // Send file directly to backend for analysis
      const data = await serviceAPI.analyzeOutfit(
        file,
        city,
        mode,
        durationSeconds,
        intervalSeconds,
        maxSamples,
        sampleEveryNFrames,
        user?.cvd_type
      );
      setResult(data);
      showToast('Analysis complete!', 'success');
      
      // After analysis, save to Firestore (no Firebase Storage to save costs)
      if (user?.username) {
        console.log('📝 Saving Outfit analysis to Firestore for user:', user.username);
        saveAnalysisToFirestore(user.username, 'outfit', data.analysis, null)
          .then(docId => {
            if (docId) {
              console.log('✓ Analysis results saved to Firestore:', docId);
              showToast('✓ Data saved to database!', 'success');
            } else {
              console.warn('⚠ Firestore returned null docId');
            }
          })
          .catch(err => {
            console.error('Error saving to Firestore:', err);
            showToast('⚠ Could not save to database', 'warning');
          });

        // TODO: Uncomment this section when upgrading to paid Firebase plan for Cloud Storage
        // const firebaseURL = await uploadFileToFirebase(file, user.username, 'outfit');
        // if (firebaseURL) {
        //   await saveAnalysisToFirestore(user.username, 'outfit', data.analysis, firebaseURL);
        //   console.log('✓ File and analysis saved to Firebase');
        // }
      } else {
        console.warn('⚠ User not authenticated');
      }
      
      if (data.errors && data.errors.length > 0) {
        data.errors.forEach((err) => showToast(err, 'error'));
      }
      if (!data.ai_available) {
        showToast('AI analysis not available. Showing basic results.', 'info');
      }
    } catch (error) {
      showToast(error.response?.data?.detail || 'Analysis failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleModeChange = (newMode) => {
    setMode(newMode);
    setFile(null); // Clear file when switching modes
    setResult(null); // Clear previous results
    setShowCamera(false);
  };

  const handleCameraCapture = (capturedFile) => {
    setFile(capturedFile);
    setShowCamera(false);
  };

  const handleDeviceCameraCapture = (capturedFile) => {
    setFile(capturedFile);
  };

  const handleDeviceVideoCapture = (capturedFile) => {
    setFile(capturedFile);
  };

  return (
    <div className="service-container">
      <div className="card">
        <h2>
          <i className="fas fa-tshirt"></i> Outfit Buddy
        </h2>
        <p>Analyze outfits with weather context using multiple input modes</p>

        <form onSubmit={handleAnalyze}>
          <div className="form-group">
            <label>Analysis Mode</label>
            <select value={mode} onChange={(e) => handleModeChange(e.target.value)}>
              <option value="image">Image Upload</option>
              <option value="video">Video Upload</option>
              <option value="camera">Server Camera (Single Frame)</option>
              <option value="realtime">Server Camera (Realtime)</option>
            </select>
            <small className="form-hint">
              {mode === 'image' && 'Upload a single outfit image'}
              {mode === 'video' && 'Upload a video - frames will be sampled'}
              {mode === 'camera' && 'Capture one frame from server webcam'}
              {mode === 'realtime' && 'Capture from server webcam for a duration'}
            </small>
          </div>

          <div className="form-group">
            <label>City (Optional)</label>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="Enter city name for weather"
            />
          </div>

          {/* File upload for image and video modes */}
          {(mode === 'image' || mode === 'video') && (
            <>
              <ImageUpload
                onFileSelect={setFile}
                accept={mode === 'image' ? 'image/*' : 'video/*'}
              />
            </>
          )}

          {/* Device camera preview for realtime modes */}
          {(mode === 'camera' || mode === 'realtime') && (
            <DeviceCameraLive
              onCapture={handleDeviceCameraCapture}
              onVideoCapture={handleDeviceVideoCapture}
              mode={mode === 'camera' ? 'image' : 'video'}
            />
          )}

          {/* Video mode parameters */}
          {mode === 'video' && (
            <div className="mode-params">
              <div className="form-group">
                <label>Max Samples</label>
                <input
                  type="number"
                  min="1"
                  max="20"
                  value={maxSamples}
                  onChange={(e) => setMaxSamples(parseInt(e.target.value))}
                />
                <small className="form-hint">Maximum number of frames to sample</small>
              </div>
              <div className="form-group">
                <label>Sample Every N Frames</label>
                <input
                  type="number"
                  min="1"
                  max="100"
                  value={sampleEveryNFrames}
                  onChange={(e) => setSampleEveryNFrames(parseInt(e.target.value))}
                />
                <small className="form-hint">Interval between sampled frames</small>
              </div>
            </div>
          )}

          {/* Realtime mode parameters */}
          {mode === 'realtime' && (
            <div className="mode-params">
              <div className="form-group">
                <label>Duration (seconds)</label>
                <input
                  type="number"
                  min="1"
                  max="60"
                  step="0.5"
                  value={durationSeconds}
                  onChange={(e) => setDurationSeconds(parseFloat(e.target.value))}
                />
                <small className="form-hint">How long to capture from camera</small>
              </div>
              <div className="form-group">
                <label>Interval (seconds)</label>
                <input
                  type="number"
                  min="1"
                  max="30"
                  step="0.5"
                  value={intervalSeconds}
                  onChange={(e) => setIntervalSeconds(parseFloat(e.target.value))}
                />
                <small className="form-hint">Time between analysis snapshots</small>
              </div>
            </div>
          )}

          {/* Camera mode info */}
          {(mode === 'camera' || mode === 'realtime') && (
            <div className="info-box">
              <i className="fas fa-info-circle"></i>
              <p>
                {mode === 'camera'
                  ? 'This will use the server\'s webcam to capture a single frame. Make sure the server has camera access.'
                  : 'This will use the server\'s webcam to capture multiple frames over time. Make sure the server has camera access.'}
              </p>
            </div>
          )}

          <button type="submit" className="btn btn-primary btn-block" disabled={loading}>
            {loading ? (
              <>
                <i className="fas fa-spinner fa-spin"></i> Analyzing...
              </>
            ) : (
              <>
                <i className="fas fa-magic"></i> Analyze Outfit
              </>
            )}
          </button>
        </form>

        {loading && <Loading message="Analyzing outfit..." />}

        {result && (
          <div className="result-container">
            <h3 className="result-title">Outfit Analysis</h3>
            {result.analysis?.weather?.city && (
              <div className="result-item">
                <h4>Weather Information</h4>
                <p>
                  <strong>City:</strong> {result.analysis.weather.city}
                </p>
                {result.analysis.weather.temperature && (
                  <p>
                    <strong>Temperature:</strong> {result.analysis.weather.temperature}°C
                  </p>
                )}
                <p>
                  <strong>Condition:</strong>{' '}
                  {result.analysis.weather.description || 'Weather unavailable'}
                </p>
              </div>
            )}
            <div className="result-item">
              <h4>Outfit Recommendation</h4>
              <p>{result.analysis?.outfit_description || 'Analysis not available'}</p>
            </div>
            
            {/* Video mode: show samples */}
            {result.analysis?.samples && result.analysis.samples.length > 0 && (
              <div className="result-item">
                <h4>Video Analysis Samples</h4>
                <p>Analyzed {result.analysis.samples.length} frames from the video</p>
                <div className="samples-list">
                  {result.analysis.samples.map((sample, idx) => (
                    <div key={idx} className="sample-item">
                      <strong>Frame {sample.index + 1}:</strong>
                      <p>{sample.outfit_description || 'No description'}</p>
                      {sample.weather && <small>Weather: {sample.weather}</small>}
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            {/* Realtime mode: show snapshots */}
            {result.analysis?.snapshots && result.analysis.snapshots.length > 0 && (
              <div className="result-item">
                <h4>Realtime Analysis Snapshots</h4>
                <p>Captured {result.analysis.snapshots.length} snapshots</p>
                <div className="samples-list">
                  {result.analysis.snapshots.map((snapshot, idx) => (
                    <div key={idx} className="sample-item">
                      <strong>Snapshot {snapshot.timestamp_index + 1}:</strong>
                      <p>{snapshot.outfit_description || 'No description'}</p>
                      {snapshot.weather && <small>Weather: {snapshot.weather}</small>}
                    </div>
                  ))}
                </div>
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
            
            {!result.ai_available && (
              <div className="result-item toast info">
                <i className="fas fa-info-circle"></i>
                <span>AI analysis not available. Please check your outfit manually.</span>
              </div>
            )}
          </div>
        )}
      </div>
      
      {showCamera && (
        <CameraPreview
          onCapture={handleCameraCapture}
          onClose={() => setShowCamera(false)}
          mode="single"
        />
      )}
    </div>
  );
};

export default OutfitBuddy;

