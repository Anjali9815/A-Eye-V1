import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import './Services.css';

const Services = () => {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return (
      <div className="services-container">
        <div className="card">
          <h2>Authentication Required</h2>
          <p>Please login or register to access our services.</p>
          <div style={{ display: 'flex', gap: '1rem', marginTop: '2rem' }}>
            <Link to="/login" className="btn btn-primary">
              Login
            </Link>
            <Link to="/register" className="btn btn-outline">
              Sign Up
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const services = [
    {
      id: 'outfit',
      name: 'Outfit Buddy',
      icon: 'fa-tshirt',
      description: 'Get weather-based outfit recommendations and color analysis',
      badge: 'Weather + AI',
      path: '/services/outfit',
    },
    {
      id: 'color',
      name: 'Color Assistant',
      icon: 'fa-palette',
      description: 'Identify colors and see colorblind simulations',
      badge: '6 CVD Types',
      path: '/services/color',
    },
    {
      id: 'charts',
      name: 'Chart Analyzer',
      icon: 'fa-chart-bar',
      description: 'Understand professional charts and data visualizations',
      badge: 'Professional',
      path: '/services/charts',
    },
    {
      id: 'food',
      name: 'Food Assistant',
      icon: 'fa-utensils',
      description: 'Check food freshness and safety while shopping or cooking',
      badge: 'Safety First',
      path: '/services/food',
    },
    {
      id: 'traffic',
      name: 'Traffic Assistant',
      icon: 'fa-traffic-light',
      description: 'Navigate traffic signals and signs safely',
      badge: 'Position-Based',
      path: '/services/traffic',
    },
  ];

  return (
    <div className="services-page">
      <div className="container">
        <h2 className="section-title">Our Services</h2>
        <p className="section-subtitle">Choose a service to get started</p>

        <div className="services-grid">
          {services.map((service) => (
            <Link key={service.id} to={service.path} className="service-card">
              <div className="service-icon">
                <i className={`fas ${service.icon}`}></i>
              </div>
              <h3>{service.name}</h3>
              <p>{service.description}</p>
              <div className="service-badge">{service.badge}</div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Services;

