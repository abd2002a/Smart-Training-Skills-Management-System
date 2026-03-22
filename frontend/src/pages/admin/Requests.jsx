import { useState, useEffect } from 'react';
import { trainingsAPI, employeesAPI } from '../../services/api';
import { StatusBadge, Loading, Modal, Alert } from '../../components/Common';

function AdminRequests() {
  const [requests, setRequests] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState(null);
  const [filter, setFilter] = useState('all');
  
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [showDetailsModal, setShowDetailsModal] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [requestsRes, employeesRes] = await Promise.all([
        trainingsAPI.getAllRequests(),
        employeesAPI.getAll()
      ]);
      setRequests(requestsRes.data);
      setEmployees(employeesRes.data);
    } catch (err) {
      console.error('Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  const getEmployeeDetails = (empId) => {
    return employees.find(e => e.id === empId);
  };

  const handleApprove = async (requestId) => {
    try {
      await trainingsAPI.approveRequest(requestId);
      setMessage({ type: 'success', text: 'Request approved.' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to approve.' });
    }
  };

  const handleReject = async (requestId) => {
    const notes = prompt('Enter rejection reason (optional):');
    
    try {
      await trainingsAPI.rejectRequest(requestId, notes);
      setMessage({ type: 'success', text: 'Request rejected.' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to reject.' });
    }
  };

  const handleUpdateStatus = async (requestId, status) => {
    try {
      await trainingsAPI.updateRequest(requestId, { status });
      setMessage({ type: 'success', text: 'Status updated.' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to update status.' });
    }
  };

  const filteredRequests = filter === 'all'
    ? requests
    : requests.filter(r => r.status === filter);

  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>Training Requests</h1>
      </div>

      {message && (
        <Alert type={message.type} onClose={() => setMessage(null)}>
          {message.text}
        </Alert>
      )}

      <div className="stats-grid" style={{ marginBottom: '1rem' }}>
        {['requested', 'eligible', 'approved', 'in_progress', 'finished', 'rejected'].map(status => (
          <div key={status} className="stat-card" style={{ cursor: 'pointer' }} onClick={() => setFilter(status)}>
            <h3 style={{ textTransform: 'capitalize' }}>{status.replace('_', ' ')}</h3>
            <div className="value">{requests.filter(r => r.status === status).length}</div>
          </div>
        ))}
      </div>

      <div className="tabs">
        {['all', 'requested', 'eligible', 'not_eligible', 'approved', 'rejected', 'in_progress', 'finished'].map(status => (
          <button
            key={status}
            className={`tab ${filter === status ? 'active' : ''}`}
            onClick={() => setFilter(status)}
          >
            {status === 'all' ? 'All' : status.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
          </button>
        ))}
      </div>

      <div className="card">
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Employee</th>
                <th>Training</th>
                <th>Status</th>
                <th>AI Score</th>
                <th>AI Reason</th>
                <th>Requested</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredRequests.map(req => {
                const emp = getEmployeeDetails(req.employee_id);
                return (
                  <tr key={req.id}>
                    <td>
                      <strong>{emp?.user?.full_name || 'Unknown'}</strong>
                      <p style={{ fontSize: '0.75rem', color: 'var(--text-light)' }}>
                        {emp?.employee_code}
                      </p>
                    </td>
                    <td>
                      <strong>{req.training?.title}</strong>
                      <p style={{ fontSize: '0.75rem', color: 'var(--text-light)' }}>
                        {req.training?.start_date}
                      </p>
                    </td>
                    <td><StatusBadge status={req.status} /></td>
                    <td>
                      {req.ai_recommendation_score !== null ? (
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <div className="progress-bar" style={{ width: '50px' }}>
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
                    <td style={{ maxWidth: '200px' }}>
                      <div style={{ fontSize: '0.875rem', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {req.ai_eligibility_reason?.substring(0, 100) || '-'}
                        {req.ai_eligibility_reason?.length > 100 && '...'}
                      </div>
                    </td>
                    <td>{new Date(req.requested_at).toLocaleDateString()}</td>
                    <td>
                      <div className="actions" style={{ flexWrap: 'wrap' }}>
                        <button
                          className="btn btn-outline btn-sm"
                          onClick={() => {
                            setSelectedRequest(req);
                            setShowDetailsModal(true);
                          }}
                        >
                          Details
                        </button>
                        
                        {(req.status === 'eligible' || req.status === 'requested') && (
                          <>
                            <button
                              className="btn btn-success btn-sm"
                              onClick={() => handleApprove(req.id)}
                            >
                              Approve
                            </button>
                            <button
                              className="btn btn-danger btn-sm"
                              onClick={() => handleReject(req.id)}
                            >
                              Reject
                            </button>
                          </>
                        )}
                        
                        {req.status === 'approved' && (
                          <button
                            className="btn btn-primary btn-sm"
                            onClick={() => handleUpdateStatus(req.id, 'in_progress')}
                          >
                            Start
                          </button>
                        )}
                        
                        {/* End button removed as requested - course ends when date expires */}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <Modal
        isOpen={showDetailsModal}
        onClose={() => setShowDetailsModal(false)}
        title="Request Details"
      >
        {selectedRequest && (
          <div>
            <div style={{ marginBottom: '1rem' }}>
              <h4>Employee</h4>
              <p>{getEmployeeDetails(selectedRequest.employee_id)?.user?.full_name}</p>
              <p style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>
                {getEmployeeDetails(selectedRequest.employee_id)?.user?.email}
              </p>
            </div>
            
            <div style={{ marginBottom: '1rem' }}>
              <h4>Training</h4>
              <p>{selectedRequest.training?.title}</p>
              <p style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>
                {selectedRequest.training?.start_date} to {selectedRequest.training?.end_date}
              </p>
            </div>
            
            <div style={{ marginBottom: '1rem' }}>
              <h4>Status</h4>
              <StatusBadge status={selectedRequest.status} />
            </div>
            
            <div style={{ marginBottom: '1rem' }}>
              <h4>AI Analysis</h4>
              <div style={{ padding: '1rem', background: 'var(--background)', borderRadius: '6px' }}>
                <p><strong>Score:</strong> {selectedRequest.ai_recommendation_score !== null ? `${Math.round(selectedRequest.ai_recommendation_score * 100)}%` : 'N/A'}</p>
                <p style={{ marginTop: '0.5rem' }}><strong>Reason:</strong></p>
                <p style={{ color: 'var(--text-light)' }}>{selectedRequest.ai_eligibility_reason || 'No analysis available'}</p>
              </div>
            </div>
            
            {selectedRequest.admin_notes && (
              <div>
                <h4>Admin Notes</h4>
                <p>{selectedRequest.admin_notes}</p>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}

export default AdminRequests;
