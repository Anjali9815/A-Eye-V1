import { useRef, useEffect, useState } from 'react';
import './DeviceCameraLive.css';

const DeviceCameraLive = ({ onCapture, onVideoCapture, mode = 'image', countdown = 0 }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  
  const [stream, setStream] = useState(null);
  const [error, setError] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [capturedImage, setCapturedImage] = useState(null);
  const [countdownValue, setCountdownValue] = useState(0);
  const [isCountingDown, setIsCountingDown] = useState(false);

  useEffect(() => {
    startCamera();
    return () => {
      stopCamera();
    };
  }, []);

  // Reconnect stream to video when capturedImage is cleared
  useEffect(() => {
    if (!capturedImage && stream && videoRef.current) {
      videoRef.current.srcObject = stream;
      videoRef.current.play().catch(err => console.log('Play error:', err));
    }
  }, [capturedImage, stream]);

  useEffect(() => {
    if (!isRecording) {
      setRecordingTime(0);
      return;
    }
    
    const interval = setInterval(() => {
      setRecordingTime(prev => prev + 1);
    }, 1000);
    
    return () => clearInterval(interval);
  }, [isRecording]);

  const startCamera = async () => {
    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
        audio: mode === 'video',
      });
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
        // Ensure video plays
        videoRef.current.play().catch(err => console.log('Play error:', err));
      }
      setError(null);
    } catch (err) {
      setError('Unable to access camera. Please check permissions.');
      console.error('Camera error:', err);
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      setStream(null);
    }
  };

  const captureImage = () => {
    // Always use 3 second countdown for user to adjust
    setIsCountingDown(true);
    setCountdownValue(3);
    
    const countdownInterval = setInterval(() => {
      setCountdownValue((prev) => {
        if (prev <= 1) {
          clearInterval(countdownInterval);
          setIsCountingDown(false);
          performCapture();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  };

  const performCapture = () => {
    if (videoRef.current && canvasRef.current) {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      const context = canvas.getContext('2d');

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      context.drawImage(video, 0, 0);

      canvas.toBlob((blob) => {
        const file = new File([blob], 'camera-capture.jpg', { type: 'image/jpeg' });
        const imageUrl = URL.createObjectURL(blob);
        setCapturedImage(imageUrl);
        if (onCapture) {
          onCapture(file);
        }
      }, 'image/jpeg', 0.95);
    }
  };

  const startRecording = () => {
    if (!stream) return;
    
    chunksRef.current = [];
    const options = { mimeType: 'video/webm' };
    
    try {
      const mediaRecorder = new MediaRecorder(stream, options);
      mediaRecorderRef.current = mediaRecorder;
      
      mediaRecorder.ondataavailable = (e) => {
        chunksRef.current.push(e.data);
      };
      
      mediaRecorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'video/webm' });
        const file = new File([blob], 'camera-video.webm', { type: 'video/webm' });
        if (onVideoCapture) {
          onVideoCapture(file);
        }
      };
      
      mediaRecorder.start();
      setIsRecording(true);
    } catch (err) {
      setError('Unable to start recording: ' + err.message);
      console.error('Recording error:', err);
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
    }
  };

  if (error) {
    return (
      <div className="device-camera-container">
        <div className="camera-error-box">
          <i className="fas fa-exclamation-triangle"></i>
          <p>{error}</p>
        </div>
      </div>
    );
  }

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="device-camera-container">
      {!capturedImage && (
        <>
          <div className="camera-preview-box">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="camera-video-stream"
            />
            <canvas ref={canvasRef} style={{ display: 'none' }} />
            
            {isCountingDown && countdownValue > 0 && (
              <div className="countdown-overlay">
                <div className="countdown-number">{countdownValue}</div>
                <div className="countdown-text">Get ready...</div>
              </div>
            )}
            
            {isRecording && (
              <div className="recording-indicator">
                <span className="recording-dot"></span>
                Recording: {formatTime(recordingTime)}
              </div>
            )}
          </div>

          <div className="camera-controls">
            {mode === 'image' ? (
              <button
                type="button"
                className="btn btn-primary btn-capture"
                onClick={captureImage}
                disabled={isCountingDown}
              >
                <i className="fas fa-camera"></i> {isCountingDown ? 'Capturing...' : 'Capture Photo'}
              </button>
            ) : (
              <>
                {!isRecording ? (
                  <button
                    type="button"
                    className="btn btn-primary btn-record"
                    onClick={startRecording}
                  >
                    <i className="fas fa-circle"></i> Start Recording
                  </button>
                ) : (
                  <button
                    type="button"
                    className="btn btn-danger btn-record"
                    onClick={stopRecording}
                  >
                    <i className="fas fa-stop"></i> Stop Recording
                  </button>
                )}
              </>
            )}
          </div>
        </>
      )}

      {capturedImage && mode === 'image' && (
        <>
          <div className="camera-preview-box">
            <img src={capturedImage} alt="Captured" className="camera-video-stream" />
          </div>

          <div className="camera-controls">
            <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', width: '100%' }}>
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => {
                  setCapturedImage(null);
                }}
              >
                <i className="fas fa-redo"></i> Retake
              </button>
              <button
                type="button"
                className="btn btn-success"
                disabled
                style={{ opacity: 0.7 }}
              >
                <i className="fas fa-check"></i> Photo Ready
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default DeviceCameraLive;
