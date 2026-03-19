import { useState, useRef, useEffect } from 'react';
import './AudioPlayer.css';

const AudioPlayer = ({ audioData, autoPlay = false }) => {
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef(null);

  // Support both URL-based and base64-encoded audio
  const audioSrc = audioData?.audio_url 
    ? `http://localhost:8000${audioData.audio_url}`
    : audioData?.data_url;

  // Auto-play when audioMode is enabled
  useEffect(() => {
    if (autoPlay && audioRef.current && audioSrc) {
      audioRef.current.play()
        .then(() => setIsPlaying(true))
        .catch(err => console.log('Auto-play prevented:', err));
    }
  }, [autoPlay, audioSrc]);

  if (!audioData || !audioSrc) {
    return null;
  }

  const togglePlay = () => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause();
      } else {
        audioRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  const handleEnded = () => {
    setIsPlaying(false);
  };

  return (
    <div className="audio-player">
      <audio
        ref={audioRef}
        src={audioSrc}
        onEnded={handleEnded}
        preload="auto"
      />
      <button onClick={togglePlay} className="audio-button">
        <i className={`fas ${isPlaying ? 'fa-pause' : 'fa-play'}`}></i>
        {isPlaying ? ' Pause Audio' : ' Play Audio'}
      </button>
    </div>
  );
};

export default AudioPlayer;
