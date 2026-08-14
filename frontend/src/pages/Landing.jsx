import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Landing() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="landing-page">
      <header className="landing-header">
        <div className="landing-logo">
          <span className="logo">Z2</span>
          <span className="logo-text">Notes</span>
        </div>
        <nav className="landing-nav">
          <a href="#features">Features</a>
          <a href="#security">Security</a>
          {isAuthenticated ? (
            <Link to="/dashboard" className="btn btn-primary">Go to Dashboard</Link>
          ) : (
            <>
              <Link to="/login" className="btn">Sign in</Link>
              <Link to="/register" className="btn btn-primary">Get Started</Link>
            </>
          )}
        </nav>
      </header>

      <section className="landing-hero">
        <h1>Organize your thoughts.<br />Ship your ideas.</h1>
        <p className="landing-subtitle">
          Z2 Notes is a secure, fast, and modern notes platform built for teams and individuals.
          Create notes, organize boards, and stay productive — all in one place.
        </p>
        <div className="landing-cta">
          {isAuthenticated ? (
            <Link to="/dashboard" className="btn btn-primary btn-lg">Open Dashboard</Link>
          ) : (
            <>
              <Link to="/register" className="btn btn-primary btn-lg">Start Free</Link>
              <Link to="/login" className="btn btn-lg">Sign In</Link>
            </>
          )}
        </div>
      </section>

      <section id="features" className="landing-features">
        <h2>Everything you need</h2>
        <div className="landing-feature-grid">
          <div className="landing-feature">
            <span className="feature-icon">📝</span>
            <h3>Rich Notes</h3>
            <p>Create, edit, and organize notes with full CRUD support and instant search.</p>
          </div>
          <div className="landing-feature">
            <span className="feature-icon">📋</span>
            <h3>Boards</h3>
            <p>Organize notes into visual boards for better project management.</p>
          </div>
          <div className="landing-feature">
            <span className="feature-icon">🔐</span>
            <h3>Secure by Default</h3>
            <p>JWT authentication, bcrypt hashing, rate limiting, and security headers built in.</p>
          </div>
          <div className="landing-feature">
            <span className="feature-icon">📱</span>
            <h3>Mobile Ready</h3>
            <p>Fully responsive design that works beautifully on any device.</p>
          </div>
          <div className="landing-feature">
            <span className="feature-icon">⚡</span>
            <h3>Fast Performance</h3>
            <p>Redis caching, database connection pooling, and optimized queries.</p>
          </div>
          <div className="landing-feature">
            <span className="feature-icon">📊</span>
            <h3>Monitoring</h3>
            <p>Prometheus metrics, Grafana dashboards, and Sentry error tracking.</p>
          </div>
        </div>
      </section>

      <section id="security" className="landing-security">
        <h2>Enterprise-grade security</h2>
        <div className="landing-security-grid">
          <div className="security-item">
            <h3>JWT Authentication</h3>
            <p>Tokens with issuer/audience validation, 60-minute expiry, and bcrypt password hashing.</p>
          </div>
          <div className="security-item">
            <h3>Rate Limiting</h3>
            <p>Sliding window rate limiting protects against abuse and brute-force attacks.</p>
          </div>
          <div className="security-item">
            <h3>Security Headers</h3>
            <p>HSTS, X-Frame-Options, CSP, and Permissions-Policy on every response.</p>
          </div>
          <div className="security-item">
            <h3>Secret Management</h3>
            <p>All secrets stored in environment variables. Production fails fast on insecure config.</p>
          </div>
        </div>
      </section>

      <footer className="landing-footer">
        <p>© 2026 Z2 Notes. Built with FastAPI + React.</p>
      </footer>
    </div>
  );
}