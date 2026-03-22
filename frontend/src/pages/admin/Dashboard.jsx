import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { analyticsAPI } from '../../services/api';
import { Loading } from '../../components/Common';

function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    setError(null);
    try {
      const res = await analyticsAPI.getDashboardStats();
      setStats(res.data);
    } catch (err) {
      console.error('Error loading stats:', err);
      setError(err.response?.status === 401
        ? 'Session expired. Please login again.'
        : err.response?.data?.detail || 'Failed to load dashboard. Check if backend is running.');
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <Loading />;
  if (error) {
    return (
      <div>
        <div className="header"><h1>Admin Dashboard</h1></div>
        <div className="alert alert-danger">
          <strong>Error:</strong> {error}
          <div style={{ marginTop: '0.5rem' }}>
            <button className="btn btn-primary" onClick={loadStats}>Retry</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="header">
        <h1>Admin Dashboard</h1>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <h3>Total Employees</h3>
          <div className="value">{stats?.employees || 0}</div>
          <Link to="/admin/employees" style={{ fontSize: '0.875rem', color: 'var(--primary)' }}>
            Manage Employees
          </Link>
        </div>
        <div className="stat-card">
          <h3>Jobs</h3>
          <div className="value">{stats?.jobs || 0}</div>
          <Link to="/admin/jobs" style={{ fontSize: '0.875rem', color: 'var(--primary)' }}>
            Manage Jobs
          </Link>
        </div>
        <div className="stat-card">
          <h3>Training Courses</h3>
          <div className="value">{stats?.trainings || 0}</div>
          <Link to="/admin/trainings" style={{ fontSize: '0.875rem', color: 'var(--primary)' }}>
            Manage Trainings
          </Link>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Training Requests Overview</h3>
          <Link to="/admin/requests" className="btn btn-primary btn-sm">View All Requests</Link>
        </div>
        
        <div className="stats-grid">
          <div style={{ textAlign: 'center', padding: '1rem' }}>
            <div style={{ fontSize: '2rem', fontWeight: '700', color: 'var(--primary)' }}>
              {stats?.training_requests?.total || 0}
            </div>
            <div style={{ color: 'var(--text-light)' }}>Total Requests</div>
          </div>
          
          {stats?.training_requests?.by_status && Object.entries(stats.training_requests.by_status).map(([status, count]) => (
            <div key={status} style={{ textAlign: 'center', padding: '1rem' }}>
              <div style={{ fontSize: '1.5rem', fontWeight: '600' }}>{count}</div>
              <div style={{ color: 'var(--text-light)', textTransform: 'capitalize' }}>
                {status.replace('_', ' ')}
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid-2" style={{ marginTop: '1rem' }}>
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>Quick Actions</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <Link to="/admin/employees" className="btn btn-outline">Manage Employees</Link>
            <Link to="/admin/trainings" className="btn btn-outline">Create New Training</Link>
            <Link to="/admin/requests" className="btn btn-outline">Review Pending Requests</Link>
            <Link to="/admin/analytics" className="btn btn-outline">View AI Analytics</Link>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>System Info</h3>
          <div style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>
            <p style={{ marginBottom: '0.5rem' }}>
              <strong>AI Model:</strong> Ollama (LLaMA/Qwen)
            </p>
            <p style={{ marginBottom: '0.5rem' }}>
              <strong>Database:</strong> SQLite/PostgreSQL
            </p>
            <p style={{ marginBottom: '0.5rem' }}>
              <strong>Backend:</strong> FastAPI
            </p>
            <p>
              <strong>Frontend:</strong> React
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default AdminDashboard;
