import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import Loading from '../common/Loading';
import './Auth.css';

const Register = () => {
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    cvd_type: 'deuteranomaly',
  });
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    const result = await register(
      formData.username,
      formData.email,
      formData.password,
      formData.cvd_type
    );

    if (result.success) {
      showToast('Registration successful!', 'success');
      navigate('/services');
    } else {
      showToast(result.error || 'Registration failed', 'error');
    }

    setLoading(false);
  };

  if (loading) {
    return <Loading message="Registering..." />;
  }

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h2>Sign Up</h2>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Username</label>
            <input
              type="text"
              name="username"
              value={formData.username}
              onChange={handleChange}
              required
            />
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
            <label>Password</label>
            <input
              type="password"
              name="password"
              value={formData.password}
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
          </div>
          <button type="submit" className="btn btn-primary btn-block">
            Sign Up
          </button>
        </form>
        <p className="auth-footer">
          Already have an account? <Link to="/login">Login</Link>
        </p>
      </div>
    </div>
  );
};

export default Register;

