import { createContext, useContext, useState, useEffect } from 'react';

const SettingsContext = createContext(null);

export const useSettings = () => {
  const context = useContext(SettingsContext);
  if (!context) {
    throw new Error('useSettings must be used within SettingsProvider');
  }
  return context;
};

export const SettingsProvider = ({ children }) => {
  const [audioMode, setAudioMode] = useState(() => {
    const saved = localStorage.getItem('audioMode');
    return saved === 'true' || saved === null; // Default to true if not set
  });

  useEffect(() => {
    localStorage.setItem('audioMode', audioMode.toString());
  }, [audioMode]);

  const toggleAudioMode = () => {
    setAudioMode((prev) => !prev);
  };

  const value = {
    audioMode,
    setAudioMode,
    toggleAudioMode,
  };

  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>;
};

