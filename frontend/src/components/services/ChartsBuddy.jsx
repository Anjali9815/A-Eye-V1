import { useState } from 'react';
import { serviceAPI } from '../../services/api';
import { useToast } from '../../contexts/ToastContext';
import { useSettings } from '../../contexts/SettingsContext';
import Loading from '../common/Loading';
import ImageUpload from '../common/ImageUpload';
import CameraPreview from '../common/CameraPreview';
import AudioPlayer from '../common/AudioPlayer';
import './Service.css';

const ChartsBuddy = () => {
  const [mode, setMode] = useState('image');
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [showCamera, setShowCamera] = useState(false);
  
  const [durationSeconds, setDurationSeconds] = useState(10);
  const [intervalSeconds, setIntervalSeconds] = useState(5);
  const [maxSamples, setMaxSamples] = useState(5);
  const [sampleEveryNFrames, setSampleEveryNFrames] = useState(30);
  
  const { showToast } = useToast();
  const { audioMode } = useSettings();

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if ((mode === 'image' || mode === 'video') && !file) {
      showToast(`Please select an ${mode === 'image' ? 'image' : 'video'} file`, 'error');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const data = await serviceAPI.analyzeChart(
        file,
        mode,
        durationSeconds,
        intervalSeconds,
        maxSamples,
        sampleEveryNFrames
      );
      setResult(data);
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
    setShowCamera(false);
  };

  const handleCameraCapture = (capturedFile) => {
    setFile(capturedFile);
    setShowCamera(false);
  };

  return (
    <div className="service-container">
      <div className="card">
        <h2>
          <i className="fas fa-chart-bar"></i> Chart Analyzer
        </h2>
        <p>Analyze charts and graphs for students, professionals, and artists with colorblind accessibility</p>

        <form onSubmit={handleAnalyze}>
          <div className="form-group">
            <label>Analysis Mode</label>
            <select value={mode} onChange={(e) => handleModeChange(e.target.value)}>
              <option value="image">📷 Upload Image (.png, .jpeg, .jpg)</option>
              <option value="video">🎥 Upload Video</option>
              <option value="camera">📸 Capture Single Frame</option>
              <option value="realtime">🎬 Realtime Video Analysis</option>
            </select>
            <small className="form-hint">
              {mode === 'image' && '📊 Upload a chart image - best for single diagrams, graphs, or infographics'}
              {mode === 'video' && '🎞️ Upload a video - frames will be sampled for analysis'}
              {mode === 'camera' && '📷 Capture one frame from your device camera'}
              {mode === 'realtime' && '🎥 Live analysis from your device camera for a set duration'}
            </small>
          </div>

          {(mode === 'image' || mode === 'video') && (
            <>
              {!file ? (
                <ImageUpload
                  onFileSelect={setFile}
                  accept={mode === 'image' ? 'image/*' : 'video/*'}
                />
              ) : (
                <div className="file-preview" style={{ 
                  background: 'var(--light-bg)',
                  border: '2px dashed var(--border-color)',
                  borderRadius: '12px',
                  padding: '2rem',
                  textAlign: 'center',
                  marginBottom: '1rem'
                }}>
                  <div style={{ position: 'relative', display: 'inline-block' }}>
                    <img
                      src={URL.createObjectURL(file)}
                      alt="Preview"
                      style={{ 
                        maxWidth: '100%', 
                        maxHeight: '300px', 
                        borderRadius: '8px',
                        boxShadow: '0 4px 12px rgba(0,0,0,0.1)'
                      }}
                    />
                  </div>
                  <div style={{ marginTop: '1rem', display: 'flex', gap: '10px', justifyContent: 'center' }}>
                    <button
                      type="button"
                      className="btn btn-outline"
                      onClick={() => setFile(null)}
                    >
                      <i className="fas fa-times"></i> Remove
                    </button>
                    <button
                      type="button"
                      className="btn btn-outline"
                      onClick={() => setShowCamera(true)}
                    >
                      <i className="fas fa-camera"></i> Use Camera Instead
                    </button>
                  </div>
                </div>
              )}
              {!file && mode === 'image' && (
                <div style={{ marginTop: '1rem', textAlign: 'center' }}>
                  <button
                    type="button"
                    className="btn btn-outline"
                    onClick={() => setShowCamera(true)}
                  >
                    <i className="fas fa-camera"></i> Use Device Camera
                  </button>
                </div>
              )}
            </>
          )}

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

          {(mode === 'camera' || mode === 'realtime') && (
            <div className="info-box">
              <i className="fas fa-info-circle"></i>
              <p>
                {mode === 'camera'
                  ? '📸 This will use your device camera to capture a single frame. Perfect for analyzing printed charts or presentations.'
                  : '🎥 This will continuously analyze from your device camera. Ideal for live presentations or moving through multiple charts.'}
              </p>
            </div>
          )}

          <button type="submit" className="btn btn-primary btn-block" disabled={loading}>
            <i className="fas fa-chart-line"></i> Analyze Chart
          </button>
        </form>

        {loading && <Loading message="Analyzing chart..." />}

        {result && (
          <div className="result-container">
            <h3 className="result-title">📊 Chart Analysis Results</h3>
            
            <div className="result-item">
              <h4>📋 Chart Type</h4>
              <p><strong>{result.analysis?.chart_type || 'Unknown'}</strong></p>
            </div>
            
            <div className="result-item">
              <h4>📖 What This Shows</h4>
              <div style={{ 
                whiteSpace: 'pre-line', 
                lineHeight: '1.6',
                background: 'var(--light-bg)',
                padding: '1rem',
                borderRadius: '8px',
                border: '2px solid var(--border-color)'
              }}>
                {result.analysis?.ai_description || 'Description not available'}
              </div>
            </div>
            
            {result.analysis?.audio && (
              <div className="result-item">
                <h4>🔊 Audio Guidance</h4>
                <AudioPlayer audioData={result.analysis.audio} autoPlay={audioMode} />
              </div>
            )}
            {result.analysis?.samples && result.analysis.samples.length > 0 && (
              <div className="result-item">
                <h4>Video Analysis Samples</h4>
                <p>Analyzed {result.analysis.samples.length} frames from the video</p>
                <div className="samples-list">
                  {result.analysis.samples.map((sample, idx) => (
                    <div key={idx} className="sample-item">
                      <strong>Frame {sample.index + 1}:</strong>
                      <p>{sample.ai_description || 'No description'}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {result.analysis?.snapshots && result.analysis.snapshots.length > 0 && (
              <div className="result-item">
                <h4>Realtime Analysis Snapshots</h4>
                <p>Captured {result.analysis.snapshots.length} snapshots</p>
                <div className="samples-list">
                  {result.analysis.snapshots.map((snapshot, idx) => (
                    <div key={idx} className="sample-item">
                      <strong>Snapshot {snapshot.timestamp_index + 1}:</strong>
                      <p>{snapshot.ai_description || 'No description'}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {!result.ai_available && (
              <div className="result-item toast info">
                <i className="fas fa-info-circle"></i>
                <span>AI analysis not available. Please review the chart manually.</span>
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

export default ChartsBuddy;
