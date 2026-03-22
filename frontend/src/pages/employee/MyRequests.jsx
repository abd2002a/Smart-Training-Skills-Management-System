import { useState, useEffect } from 'react';
import { trainingsAPI } from '../../services/api';
import { StatusBadge, Loading } from '../../components/Common';

function EmployeeMyRequests() {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    loadRequests();
  }, []);

  const loadRequests = async () => {
    try {
      const res = await trainingsAPI.getMyRequests();
      setRequests(res.data);
    } catch (err) {
      console.error('Error loading requests:', err);
    } finally {
      setLoading(false);
    }
  };

  const filteredRequests = filter === 'all' 
    ? requests 
    : requests.filter(r => r.status === filter);

  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>My Training Requests</h1>
      </div>

      <div className="tabs">
        {['all', 'requested', 'eligible', 'approved', 'rejected', 'in_progress', 'finished'].map(status => (
          <button
            key={status}
            className={`tab ${filter === status ? 'active' : ''}`}
            onClick={() => setFilter(status)}
          >
            {status === 'all' ? 'All' : status.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
            {status !== 'all' && (
              <span style={{ marginLeft: '0.5rem', opacity: 0.7 }}>
                ({requests.filter(r => r.status === status).length})
              </span>
            )}
          </button>
        ))}
      </div>

      {filteredRequests.length === 0 ? (
        <div className="empty-state">
          <h3>No Requests Found</h3>
          <p>
            {filter === 'all' 
              ? "You haven't made any training requests yet."
              : `No requests with status "${filter}".`}
          </p>
        </div>
      ) : (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Training</th>
                <th>Status</th>
                <th>AI Analysis</th>
                <th>Score</th>
                <th>Requested</th>
              </tr>
            </thead>
            <tbody>
              {filteredRequests.map(req => (
                <tr key={req.id}>
                  <td>
                    <strong>{req.training?.title}</strong>
                    <p style={{ fontSize: '0.75rem', color: 'var(--text-light)' }}>
                      {req.training?.start_date} to {req.training?.end_date}
                    </p>
                  </td>
                  <td><StatusBadge status={req.status} /></td>
                  <td>
                    <div style={{ maxWidth: '300px' }}>
                      {req.ai_eligibility_reason || '-'}
                    </div>
                  </td>
                  <td>
                    {req.ai_recommendation_score !== null ? (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <div className="progress-bar" style={{ width: '60px' }}>
                          <div 
                            className="fill" 
                            style={{ width: `${req.ai_recommendation_score * 100}%` }}
                          />
                        </div>
                        <span style={{ fontSize: '0.875rem' }}>
                          {Math.round(req.ai_recommendation_score * 100)}%
                        </span>
                      </div>
                    ) : '-'}
                  </td>
                  <td>{new Date(req.requested_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="card" style={{ marginTop: '2rem' }}>
        <h3 className="card-title" style={{ marginBottom: '1rem' }}>Request Status Guide</h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
          <div>
            <StatusBadge status="requested" /> 
            <p style={{ fontSize: '0.875rem', marginTop: '0.5rem' }}>Request submitted, pending AI evaluation</p>
          </div>
          <div>
            <StatusBadge status="eligible" />
            <p style={{ fontSize: '0.875rem', marginTop: '0.5rem' }}>AI determined you're eligible, pending admin approval</p>
          </div>
          <div>
            <StatusBadge status="not_eligible" />
            <p style={{ fontSize: '0.875rem', marginTop: '0.5rem' }}>AI determined you're not eligible at this time</p>
          </div>
          <div>
            <StatusBadge status="approved" />
            <p style={{ fontSize: '0.875rem', marginTop: '0.5rem' }}>Admin approved your request</p>
          </div>
          <div>
            <StatusBadge status="rejected" />
            <p style={{ fontSize: '0.875rem', marginTop: '0.5rem' }}>Admin rejected your request</p>
          </div>
          <div>
            <StatusBadge status="in_progress" />
            <p style={{ fontSize: '0.875rem', marginTop: '0.5rem' }}>Training is currently in progress</p>
          </div>
          <div>
            <StatusBadge status="finished" />
            <p style={{ fontSize: '0.875rem', marginTop: '0.5rem' }}>Training completed</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default EmployeeMyRequests;
