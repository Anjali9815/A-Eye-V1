import { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../contexts/ToastContext';
import { authAPI } from '../services/api';
import Loading from '../components/common/Loading';
import './Profile.css';

const Profile = () => {
  const { user, updateUser } = useAuth();
  const { showToast } = useToast();
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    cvd_type: 'normal',
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadProfile();
  }, []);

  const loadProfile = async () => {
    try {
      const profile = await authAPI.getProfile();
      setFormData({
        username: profile.username || '',
        email: profile.email || '',
        cvd_type: profile.cvd_type || 'normal',
      });
      setLoading(false);
    } catch (error) {
      showToast('Failed to load profile', 'error');
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);

    try {
      await authAPI.updateProfile(formData);
      showToast('Profile updated successfully!', 'success');
      // Update user context
      updateUser({ cvd_type: formData.cvd_type, email: formData.email });
    } catch (error) {
      showToast(error.response?.data?.detail || 'Failed to update profile', 'error');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <Loading message="Loading profile..." />;
  }

  return (
    <div className="profile-container">
      <div className="card profile-card">
        <h2>
          <i className="fas fa-user-circle"></i> My Profile
        </h2>
        <p className="profile-subtitle">Manage your account settings and color vision type</p>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Username</label>
            <input
              type="text"
              name="username"
              value={formData.username}
              disabled
              className="input-disabled"
            />
            <small className="form-hint">Username cannot be changed</small>
          </div>

          <div className="form-group">
            <label>Email</label>
            <input
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              required
            />
          </div>

          <div className="form-group">
            <label>Color Vision Type</label>
            <select
              name="cvd_type"
              value={formData.cvd_type}
              onChange={handleChange}
              required
            >
              <option value="normal">Normal Vision</option>
              <option value="protanopia">Protanopia (Red-deficient)</option>
              <option value="protanomaly">Protanomaly (Weak red)</option>
              <option value="deuteranopia">Deuteranopia (Green-deficient)</option>
              <option value="deuteranomaly">Deuteranomaly (Weak green - Most Common)</option>
              <option value="tritanopia">Tritanopia (Blue-deficient)</option>
              <option value="tritanomaly">Tritanomaly (Weak blue)</option>
            </select>
            <small className="form-hint">
              This setting will be used across all services for personalized analysis
            </small>
          </div>

          <div className="info-box">
            <i className="fas fa-info-circle"></i>
            <p>
              Your color vision type helps our AI provide more accurate and personalized
              recommendations across all services including Food, Outfit, Traffic, and Color analysis.
            </p>
          </div>

          <button 
            type="submit" 
            className="btn btn-primary btn-block" 
            disabled={saving}
          >
            {saving ? (
              <>
                <i className="fas fa-spinner fa-spin"></i> Saving...
              </>
            ) : (
              <>
                <i className="fas fa-save"></i> Save Changes
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
};

export default Profile;
