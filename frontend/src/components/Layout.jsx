import { useState, useEffect } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Alert } from './Common';

function Layout() {
  const { user, logout, isAdmin, demoMode } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [globalMessage, setGlobalMessage] = useState(null);

  // Listen for global API error events and show an alert at the top of the page
  useEffect(() => {
    const handler = (event) => {
      const { type, message } = event.detail || {};
      if (!message) return;
      setGlobalMessage({ type: type || 'error', text: message });
    };

    window.addEventListener('global-api-error', handler);
    return () => window.removeEventListener('global-api-error', handler);
  }, []);

  // Auto-hide the global alert after a short duration
  useEffect(() => {
    if (!globalMessage) return;
    const timer = setTimeout(() => setGlobalMessage(null), 4000);
    return () => clearTimeout(timer);
  }, [globalMessage]);

  const adminLinks = [
    { to: '/admin', label: 'Dashboard', exact: true },
    { to: '/admin/employees', label: 'Employees' },
    { to: '/admin/jobs', label: 'Jobs' },
    { to: '/admin/trainings', label: 'Trainings' },
    { to: '/admin/requests', label: 'Requests' },
    { to: '/admin/analytics', label: 'AI Analytics' },
  ];

  const employeeLinks = [
    { to: '/employee', label: 'Dashboard', exact: true },
    { to: '/employee/profile', label: 'My Profile' },
    { to: '/employee/trainings', label: 'Training Catalog' },
    { to: '/employee/my-requests', label: 'My Requests' },
  ];

  const links = isAdmin ? adminLinks : employeeLinks;

  return (
    <div className="layout">
      <button
        type="button"
        className="sidebar-toggle"
        onClick={() => setSidebarOpen(!sidebarOpen)}
        aria-label="Toggle menu"
      >
        <span className="hamburger-line" />
        <span className="hamburger-line" />
        <span className="hamburger-line" />
      </button>
      <div
        className={`sidebar-overlay ${sidebarOpen ? 'active' : ''}`}
        onClick={() => setSidebarOpen(false)}
        aria-hidden="true"
      />
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-header">
          <h2>Training System</h2>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-light)' }}>
            {isAdmin ? 'Admin Panel' : 'Employee Portal'}
          </p>
        </div>

        {demoMode && (
          <div style={{ 
            background: '#fef3c7', 
            color: '#92400e', 
            padding: '0.5rem', 
            borderRadius: '6px', 
            fontSize: '0.75rem',
            marginBottom: '1rem',
            textAlign: 'center'
          }}>
            Demo Mode - Backend Offline
          </div>
        )}
        
        <nav>
          <ul className="sidebar-nav">
            {links.map(link => (
              <li key={link.to}>
                <NavLink 
                  to={link.to} 
                  end={link.exact}
                  className={({ isActive }) => isActive ? 'active' : ''}
                  onClick={() => setSidebarOpen(false)}
                >
                  {link.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div style={{ marginTop: 'auto', padding: '1rem 0', borderTop: '1px solid var(--border)' }}>
          <div style={{ marginBottom: '1rem' }}>
            <strong>{user?.full_name}</strong>
            <br />
            <small style={{ color: 'var(--text-light)' }}>{user?.email}</small>
          </div>
          <button onClick={logout} className="btn btn-outline" style={{ width: '100%' }}>
            Logout
          </button>
        </div>
      </aside>

      <main className="main-content">
        {globalMessage && (
          <Alert type={globalMessage.type} onClose={() => setGlobalMessage(null)}>
            {globalMessage.text}
          </Alert>
        )}
        {demoMode && (
          <div className="alert alert-warning" style={{ marginBottom: '1rem' }}>
            <strong>Demo Mode:</strong> Backend server is not running. Data shown is for demonstration only. 
            Start the backend server to use full functionality.
          </div>
        )}
        <Outlet />
      </main>
    </div>
  );
}

export default Layout;
