import { Link } from 'react-router-dom';

function Home() {
  return (
    <div className="home-page">
      <header className="home-header">
        <div className="home-nav">
          <h2>Training System</h2>
          <div className="home-nav-links">
            <Link to="/login" className="btn btn-primary">Login</Link>
          </div>
        </div>
      </header>

      <main className="home-hero">
        <div className="hero-content">
          <h1>Smart Training & Skills Management System</h1>
          <p className="hero-subtitle">
            AI-powered platform for managing employee skills, training courses, 
            and intelligent skill gap analysis.
          </p>
          <div className="hero-actions">
            <Link to="/login" className="btn btn-primary btn-lg">Sign In</Link>
          </div>
        </div>
      </main>

      <section className="home-features">
        <h2>Key Features</h2>
        <div className="features-grid">
          <div className="feature-card">
            <div className="feature-icon">👥</div>
            <h3>Employee Management</h3>
            <p>Manage employees, assign jobs, and track skill development across your organization.</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">📊</div>
            <h3>Skill Tracking</h3>
            <p>Define skills with levels, assign to employees, and set job requirements.</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">🎓</div>
            <h3>Training Courses</h3>
            <p>Create and manage training programs that help employees develop new skills.</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">🤖</div>
            <h3>AI Analysis</h3>
            <p>Intelligent skill gap detection and personalized training recommendations.</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">✅</div>
            <h3>Request Workflow</h3>
            <p>Streamlined training request process with AI eligibility evaluation.</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">📈</div>
            <h3>Analytics</h3>
            <p>Organization-wide reports on skill gaps and training effectiveness.</p>
          </div>
        </div>
      </section>

      <section className="home-roles">
        <h2>User Roles</h2>
        <div className="roles-grid">
          <div className="role-card">
            <h3>Admin</h3>
            <ul>
              <li>Manage employees, jobs, and skills</li>
              <li>Create and manage training courses</li>
              <li>Review and approve training requests</li>
              <li>View AI analytics and reports</li>
            </ul>
          </div>
          <div className="role-card">
            <h3>Employee</h3>
            <ul>
              <li>View personal profile and skills</li>
              <li>Browse available training courses</li>
              <li>Request training enrollment</li>
              <li>Track request status and progress</li>
            </ul>
          </div>
        </div>
      </section>
      <footer className="home-footer">
        <p>Smart Training & Skills Management System - Graduation Project</p>
      </footer>
    </div>
  );
}

export default Home;
