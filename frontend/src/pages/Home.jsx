import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import './Home.css';

const Home = () => {
  const { isAuthenticated } = useAuth();

  return (
    <div className="home">
      <section className="hero">
        <div className="hero-content">
          <h1>MultiTask Vision AI</h1>
          <p className="hero-subtitle">
            Empowering Colorblind Users with AI-Powered Vision Assistance
          </p>
          <p className="hero-description">
            Accessible tools for outfit matching, color detection, chart analysis, food safety, and
            traffic navigation. Designed to make you feel independent and confident.
          </p>
          <div className="hero-buttons">
            {isAuthenticated ? (
              <Link to="/services" className="btn btn-primary btn-large">
                <i className="fas fa-rocket"></i> Get Started
              </Link>
            ) : (
              <>
                <Link to="/register" className="btn btn-primary btn-large">
                  <i className="fas fa-rocket"></i> Get Started
                </Link>
                <Link to="/login" className="btn btn-outline btn-large">
                  <i className="fas fa-sign-in-alt"></i> Login
                </Link>
              </>
            )}
          </div>
        </div>
      </section>

      <section className="about">
        <div className="container">
          <h2 className="section-title">About This Project</h2>
          <div className="about-content">
            <div className="about-text">
              <p>
                MultiTask Vision AI is a comprehensive suite of tools designed to assist people with
                color vision deficiency (colorblindness). Approximately{' '}
                <strong>8% of men and 0.5% of women</strong> have some form of colorblindness, and
                this project aims to make their daily lives easier and more independent.
              </p>
              <h3>Our Mission</h3>
              <p>
                To empower colorblind individuals by providing accessible, AI-powered tools that help
                them navigate a world designed for color vision. We focus on{' '}
                <strong>position, shape, and texture</strong> rather than color, making our tools
                work for everyone.
              </p>
              <h3>Features</h3>
              <ul>
                <li>
                  <i className="fas fa-check"></i> Position-based traffic light detection (not
                  color!)
                </li>
                <li>
                  <i className="fas fa-check"></i> Texture-based food freshness analysis
                </li>
                <li>
                  <i className="fas fa-check"></i> Pattern-based chart understanding
                </li>
                <li>
                  <i className="fas fa-check"></i> AI-powered color descriptions
                </li>
                <li>
                  <i className="fas fa-check"></i> Real-time camera analysis
                </li>
                <li>
                  <i className="fas fa-check"></i> Audio feedback for hands-free use
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Home;

