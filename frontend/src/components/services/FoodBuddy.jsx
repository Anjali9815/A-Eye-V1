import { useState } from 'react';
import { serviceAPI } from '../../services/api';
import { saveAnalysisToFirestore } from '../../services/firestoreService';
import { useToast } from '../../contexts/ToastContext';
import { useSettings } from '../../contexts/SettingsContext';
import { useAuth } from '../../contexts/AuthContext';
import Loading from '../common/Loading';
import ImageUpload from '../common/ImageUpload';
import DeviceCameraLive from '../common/DeviceCameraLive';
import AudioPlayer from '../common/AudioPlayer';
import './Service.css';

const FoodBuddy = () => {
  const [mode, setMode] = useState('image');
  const [file, setFile] = useState(null);
  const [itemType, setItemType] = useState('generic');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [maxSamples, setMaxSamples] = useState(5);
  const [sampleEveryNFrames, setSampleEveryNFrames] = useState(30);
  const [durationSeconds, setDurationSeconds] = useState(10);
  const [intervalSeconds, setIntervalSeconds] = useState(5);
  const { showToast } = useToast();
  const { audioMode } = useSettings();
  const { user } = useAuth();

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      showToast('Please select or capture a file', 'error');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const apiMode = mode === 'camera' ? 'image' : mode;
      const data = await serviceAPI.analyzeFood(
        file,
        itemType,
        apiMode,
        durationSeconds,
        intervalSeconds,
        maxSamples,
        sampleEveryNFrames
      );
      setResult(data);
      showToast('Analysis complete!', 'success');

      if (user?.username) {
        const analysisToSave = data.analysis || data;
        saveAnalysisToFirestore(user.username, 'food', analysisToSave, null)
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
    setFile(null);
    setResult(null);
  };

  const getSafetyClass = (status) => {
    if (status === 'safe') return 'success';
    if (status === 'unsafe') return 'error';
    return 'info';
  };

  const getSafetyIcon = (status) => {
    if (status === 'safe') return 'check-circle';
    if (status === 'unsafe') return 'exclamation-triangle';
    return 'info-circle';
  };

  return (
    <div className="service-container">
      <div className="card">
        <h2><i className="fas fa-utensils"></i> Food Assistant</h2>
        <p>Check food freshness and safety using multiple input modes</p>

        <form onSubmit={handleAnalyze}>
          <div className="form-group">
            <label>Analysis Mode</label>
            <select value={mode} onChange={(e) => handleModeChange(e.target.value)}>
              <option value="image">Image Upload</option>
              <option value="video">Video Upload</option>
              <option value="camera">Device Camera (Single Frame)</option>
              <option value="realtime">Device Camera (Realtime)</option>
            </select>
          </div>

          <div className="form-group">
            <label>Item Type</label>
            <select value={itemType} onChange={(e) => setItemType(e.target.value)}>
              <option value="generic">Generic</option>
              <option value="banana">Banana</option>
              <option value="tomato">Tomato</option>
              <option value="avocado">Avocado</option>
              <option value="leafy greens">Leafy Greens</option>
              <option value="meat">Meat</option>
            </select>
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
            />
          )}

          {mode === 'video' && (
            <div className="mode-params">
              <div className="form-group">
                <label>Max Samples</label>
                <input type="number" min="1" max="20" value={maxSamples}
                  onChange={(e) => setMaxSamples(parseInt(e.target.value))} />
              </div>
              <div className="form-group">
                <label>Sample Every N Frames</label>
                <input type="number" min="1" max="100" value={sampleEveryNFrames}
                  onChange={(e) => setSampleEveryNFrames(parseInt(e.target.value))} />
              </div>
            </div>
          )}

          {mode === 'realtime' && (
            <div className="mode-params">
              <div className="form-group">
                <label>Duration (seconds)</label>
                <input type="number" min="1" max="60" step="0.5" value={durationSeconds}
                  onChange={(e) => setDurationSeconds(parseFloat(e.target.value))} />
              </div>
              <div className="form-group">
                <label>Interval (seconds)</label>
                <input type="number" min="1" max="30" step="0.5" value={intervalSeconds}
                  onChange={(e) => setIntervalSeconds(parseFloat(e.target.value))} />
              </div>
            </div>
          )}

          <button type="submit" className="btn btn-primary btn-block" disabled={loading}>
            {loading ? (
              <><i className="fas fa-spinner fa-spin"></i> Analyzing...</>
            ) : (
              <><i className="fas fa-shield-alt"></i> Analyze Food Safety</>
            )}
          </button>
        </form>

        {loading && <Loading message="Analyzing food..." />}

        {result && (
          <div className="result-container">
            <h3 className="result-title">Food Analysis</h3>
            <div className="result-item">
              <h4>Item Type</h4>
              <p>{result.item_type || result.analysis?.item_type || 'Unknown'}</p>
            </div>
            <div className="result-item">
              <h4>Assessment</h4>
              <p>{result.assessment || result.analysis?.assessment || 'Not available'}</p>
            </div>
            {(result.ai_analysis || result.analysis?.ai_analysis) && (
              <div className="result-item">
                <h4>AI Analysis</h4>
                <p>{result.ai_analysis || result.analysis?.ai_analysis}</p>
              </div>
            )}
            {(result.audio || result.analysis?.audio) && (
              <div className="result-item">
                <AudioPlayer audioData={result.audio || result.analysis?.audio} autoPlay={audioMode} />
              </div>
            )}
            {(result.safety_status || result.analysis?.safety_status) && (
              <div className={`result-item toast ${getSafetyClass(result.safety_status || result.analysis?.safety_status)}`}>
                <i className={`fas fa-${getSafetyIcon(result.safety_status || result.analysis?.safety_status)}`}></i>
                <strong>Safety Status:</strong> {(result.safety_status || result.analysis?.safety_status).toUpperCase()}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default FoodBuddy;
