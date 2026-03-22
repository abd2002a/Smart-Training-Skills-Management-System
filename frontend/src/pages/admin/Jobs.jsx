import { useState, useEffect } from 'react';
import { jobsAPI } from '../../services/api';
import { SkillLevel, Loading, Modal, Alert } from '../../components/Common';

function AdminJobs() {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState(null);
  
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [jobForm, setJobForm] = useState({ title: '', description: '', department: '' });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const jobsRes = await jobsAPI.getAll();
      setJobs(jobsRes.data);
    } catch (err) {
      console.error('Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateJob = async () => {
    if (!jobForm.title) return;
    
    try {
      await jobsAPI.create(jobForm);
      setMessage({ type: 'success', text: 'Job created successfully.' });
      setShowCreateModal(false);
      setJobForm({ title: '', description: '', department: '' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to create job.' });
    }
  };

  const handleDeleteJob = async (jobId) => {
    if (!confirm('Delete this job?')) return;
    
    try {
      await jobsAPI.delete(jobId);
      setMessage({ type: 'success', text: 'Job deleted.' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to delete job.' });
    }
  };



  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>Job Management</h1>
        <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
          Create Job
        </button>
      </div>

      {message && (
        <Alert type={message.type} onClose={() => setMessage(null)}>
          {message.text}
        </Alert>
      )}

      <div className="grid-2">
        {jobs.map(job => (
          <div key={job.id} className="card">
            <div className="card-header">
              <h3 className="card-title">{job.title}</h3>
              <button 
                className="btn btn-danger btn-sm"
                onClick={() => handleDeleteJob(job.id)}
              >
                Delete
              </button>
            </div>
            
            <p style={{ color: 'var(--text-light)', marginBottom: '1rem' }}>
              {job.description || 'No description'}
            </p>
            
            <p style={{ fontSize: '0.875rem', marginBottom: '1rem' }}>
              <strong>Department:</strong> {job.department || 'Not specified'}
            </p>
            
            <div>
              <strong style={{ fontSize: '0.875rem' }}>Note:</strong>
              <p style={{ color: 'var(--text-light)', fontSize: '0.875rem', marginTop: '0.5rem' }}>
                Skills are now automatically determined based on training courses. No manual skill assignment is required.
              </p>
            </div>
          </div>
        ))}
      </div>

      {/* Create Job Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Create New Job"
        footer={
          <>
            <button className="btn btn-outline" onClick={() => setShowCreateModal(false)}>Cancel</button>
            <button className="btn btn-primary" onClick={handleCreateJob}>Create</button>
          </>
        }
      >
        <div className="form-group">
          <label>Job Title *</label>
          <input
            type="text"
            className="form-control"
            value={jobForm.title}
            onChange={(e) => setJobForm({ ...jobForm, title: e.target.value })}
            placeholder="e.g., Software Developer"
          />
        </div>
        <div className="form-group">
          <label>Description</label>
          <textarea
            className="form-control"
            value={jobForm.description}
            onChange={(e) => setJobForm({ ...jobForm, description: e.target.value })}
            rows="3"
          />
        </div>
        <div className="form-group">
          <label>Department</label>
          <input
            type="text"
            className="form-control"
            value={jobForm.department}
            onChange={(e) => setJobForm({ ...jobForm, department: e.target.value })}
            placeholder="e.g., Engineering"
          />
        </div>
      </Modal>


    </div>
  );
}

export default AdminJobs;
