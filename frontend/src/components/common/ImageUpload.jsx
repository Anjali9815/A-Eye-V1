import { useState, useRef } from 'react';
import './ImageUpload.css';

const ImageUpload = ({ onFileSelect, accept = 'image/*' }) => {
  const [dragActive, setDragActive] = useState(false);
  const [fileName, setFileName] = useState(null);
  const fileInputRef = useRef(null);
  
  const isVideo = accept.includes('video');
  const uploadText = isVideo ? 'Click or drag video here' : 'Click or drag image here';

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  const handleFile = (file) => {
    setFileName(file.name);
    if (onFileSelect) {
      onFileSelect(file);
    }
  };

  const openFileDialog = () => {
    fileInputRef.current?.click();
  };

  return (
    <div className="image-upload-container">
      <div
        className={`file-upload-area ${dragActive ? 'dragover' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={openFileDialog}
      >
        <i className={`fas ${isVideo ? 'fa-video' : 'fa-cloud-upload-alt'} file-upload-icon`}></i>
        <p>{fileName || uploadText}</p>
        {fileName && (
          <button
            type="button"
            className="btn-remove"
            onClick={(e) => {
              e.stopPropagation();
              setFileName(null);
              if (fileInputRef.current) {
                fileInputRef.current.value = '';
              }
              if (onFileSelect) {
                onFileSelect(null);
              }
            }}
          >
            Remove
          </button>
        )}
      </div>
      <input
        ref={fileInputRef}
        type="file"
        accept={accept}
        onChange={handleChange}
        style={{ display: 'none' }}
      />
    </div>
  );
};

export default ImageUpload;

