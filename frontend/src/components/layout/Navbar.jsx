import { useState, useEffect, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { useSettings } from '../../contexts/SettingsContext';
import './Navbar.css';

const Navbar = () => {
  const { user, isAuthenticated, logout } = useAuth();
  const { audioMode, toggleAudioMode } = useSettings();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [profileDropdownOpen, setProfileDropdownOpen] = useState(false);
  const dropdownRef = useRef(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setProfileDropdownOpen(false);
      }
    };

    if (profileDropdownOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [profileDropdownOpen]);

  const handleLogout = () => {
    logout();
    navigate('/');
    setMenuOpen(false);
    setProfileDropdownOpen(false);
  };

  const closeMenu = () => {
    setMenuOpen(false);
  };

  const getInitials = (name) => {
    if (!name) return 'U';
    return name.charAt(0).toUpperCase();
  };

  const getAvatarColor = (name) => {
    if (!name) return '#6366f1';
    const colors = ['#6366f1', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#3b82f6', '#ef4444'];
    const index = name.charCodeAt(0) % colors.length;
    return colors[index];
  };

  return (
    <nav className="navbar">
      <div className="nav-container">
        <Link to="/" className="nav-logo" onClick={closeMenu}>
          <i className="fas fa-eye"></i>
          <span>Vision AI</span>
        </Link>
        
        <button 
          className="hamburger" 
          onClick={() => setMenuOpen(!menuOpen)}
          aria-label="Toggle menu"
        >
          <span className={menuOpen ? 'open' : ''}></span>
          <span className={menuOpen ? 'open' : ''}></span>
          <span className={menuOpen ? 'open' : ''}></span>
        </button>

        <div className={`nav-menu ${menuOpen ? 'active' : ''}`}>
          <Link to="/" className="nav-link" onClick={closeMenu}>
            Home
          </Link>
          <Link to="/services" className="nav-link" onClick={closeMenu}>
            Services
          </Link>
          
          {isAuthenticated ? (
            <>
              <button
                className="audio-toggle"
                onClick={toggleAudioMode}
                title={audioMode ? 'Disable auto-play audio' : 'Enable auto-play audio'}
              >
                <i className={`fas ${audioMode ? 'fa-volume-up' : 'fa-volume-mute'}`}></i>
              </button>
              
              <div className="profile-dropdown" ref={dropdownRef}>
                <button 
                  className="profile-avatar"
                  onClick={() => setProfileDropdownOpen(!profileDropdownOpen)}
                  style={{ backgroundColor: getAvatarColor(user?.username) }}
                >
                  {getInitials(user?.username)}
                </button>
                
                {profileDropdownOpen && (
                  <div className="dropdown-menu">
                    <div className="dropdown-header">
                      <div 
                        className="dropdown-avatar"
                        style={{ backgroundColor: getAvatarColor(user?.username) }}
                      >
                        {getInitials(user?.username)}
                      </div>
                      <div className="dropdown-user-info">
                        <div className="dropdown-username">{user?.username}</div>
                        <div className="dropdown-email">{user?.email}</div>
                      </div>
                    </div>
                    <div className="dropdown-divider"></div>
                    <button 
                      className="dropdown-item"
                      onClick={() => {
                        navigate('/profile');
                        setProfileDropdownOpen(false);
                        closeMenu();
                      }}
                    >
                      <i className="fas fa-user"></i>
                      Profile
                    </button>
                    <button 
                      className="dropdown-item logout"
                      onClick={handleLogout}
                    >
                      <i className="fas fa-sign-out-alt"></i>
                      Logout
                    </button>
                  </div>
                )}
              </div>
            </>
          ) : (
            <>
              <Link to="/login" className="nav-link" onClick={closeMenu}>
                Login
              </Link>
              <Link to="/register" className="signup-btn" onClick={closeMenu}>
                Sign Up
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
};

export default Navbar;

