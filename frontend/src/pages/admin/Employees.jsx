import { useState, useEffect } from 'react';
import { employeesAPI, jobsAPI } from '../../services/api';
import { Loading, Modal, Alert } from '../../components/Common';

function AdminEmployees() {
  const [employees, setEmployees] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState(null);

  const [selectedEmployee, setSelectedEmployee] = useState(null);
  const [showSkillModal, setShowSkillModal] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [skillForm, setSkillForm] = useState({ skill_id: '', current_level: 1 });
  const [createForm, setCreateForm] = useState({
    email: '',
    password: '',
    full_name: '',
    department: '',
    cv_file: null
  });

  useEffect(() => {
    loadData();
  }, []);

  // Auto-hide alert after a short duration
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(null), 4000);
    return () => clearTimeout(timer);
  }, [message]);

  const loadData = async () => {
    try {
      const [empRes, jobsRes] = await Promise.all([
        employeesAPI.getAll(),
        jobsAPI.getAll()
      ]);
      setEmployees(empRes.data);
      setJobs(jobsRes.data);
    } catch (err) {
      console.error('Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateEmployee = async () => {
    if (!createForm.email || !createForm.password || !createForm.full_name) {
      setMessage({ type: 'error', text: 'Please fill in all required fields.' });
      return;
    }
    if (createForm.password.length < 8) {
      setMessage({ type: 'error', text: 'Password must be at least 8 characters.' });
      return;
    }
    if (!createForm.cv_file) {
      setMessage({ type: 'error', text: 'Upload CV file.' });
      return;
    }

    try {
      const formData = new FormData();
      formData.append('email', createForm.email);
      formData.append('password', createForm.password);
      formData.append('full_name', createForm.full_name);
      if (createForm.department) formData.append('department', createForm.department);
      if (createForm.cv_file) formData.append('cv_file', createForm.cv_file);

      await employeesAPI.create(formData);

      setMessage({ type: 'success', text: 'Employee created and CV analyzed successfully. AI assigned the job automatically.' });
      setShowCreateModal(false);
      setCreateForm({ email: '', password: '', full_name: '', department: '', cv_file: null });

      // Add a small delay to ensure CV processing is complete
      setTimeout(() => {
        loadData();
      }, 1000);
    } catch (err) {
      const detail = err.response?.data?.detail;
      let errorText = 'Failed to create employee.';

      if (typeof detail === 'string') {
        errorText = detail;
      } else if (Array.isArray(detail)) {
        const msgs = detail
          .map((d) => (typeof d?.msg === 'string' ? d.msg : 'Validation error'))
          .join(' | ');
        if (msgs.trim()) errorText = msgs;
      } else if (detail && typeof detail === 'object' && typeof detail.msg === 'string') {
        errorText = detail.msg;
      }

      setMessage({ type: 'error', text: errorText });
    }
  };

  const handleDeleteEmployee = async (empId, empName) => {
    if (!confirm(`Delete employee "${empName}"? This will also delete their user account.`)) return;

    try {
      await employeesAPI.delete(empId);
      setMessage({ type: 'success', text: 'Employee deleted successfully.' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to delete employee.' });
    }
  };

  const handleAssignJob = async (empId, jobId) => {
    try {
      await employeesAPI.update(empId, { job_id: jobId || null });
      setMessage({ type: 'success', text: 'Job assignment updated.' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to update job assignment.' });
    }
  };

  const handleAddSkill = async () => {
    if (!selectedEmployee || !skillForm.skill_id) return;

    try {
      await employeesAPI.addSkill(selectedEmployee.id, {
        skill_id: parseInt(skillForm.skill_id),
        current_level: parseInt(skillForm.current_level)
      });
      setMessage({ type: 'success', text: 'Skill added successfully.' });
      setShowSkillModal(false);
      setSkillForm({ skill_id: '', current_level: 1 });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to add skill.' });
    }
  };

  const handleRemoveSkill = async (empId, skillId) => {
    if (!confirm('Remove this skill from the employee?')) return;

    try {
      await employeesAPI.removeSkill(empId, skillId);
      setMessage({ type: 'success', text: 'Skill removed.' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to remove skill.' });
    }
  };

  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>Employee Management</h1>
        <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
          Add Employee
        </button>
      </div>

      {message && (
        <Alert type={message.type} onClose={() => setMessage(null)}>
          {message.text}
        </Alert>
      )}

      <div className="table-container card">
        <table>
          <thead>
            <tr>
              <th>Employee</th>
              <th>Code</th>
              <th>Job</th>
              <th>Skills</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {employees.map(emp => (
              <tr key={emp.id}>
                <td>
                  <strong>{emp.user?.full_name}</strong>
                  <p style={{ fontSize: '0.75rem', color: 'var(--text-light)' }}>
                    {emp.user?.email}
                  </p>
                </td>
                <td>{emp.employee_code}</td>
                <td>
                  <select
                    value={emp.job_id || ''}
                    onChange={(e) => handleAssignJob(emp.id, e.target.value)}
                    className="form-control"
                    style={{ minWidth: '150px' }}
                  >
                    <option value="">No Job Assigned</option>
                    {jobs.map(job => (
                      <option key={job.id} value={job.id}>{job.title}</option>
                    ))}
                  </select>
                </td>
                <td>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.25rem' }}>
                    {emp.skills?.map(es => (
                      <span
                        key={es.id}
                        className="badge badge-info"
                        title={`مستوى ${es.proficiency_level}/5 (مستخرج من السيرة بالذكاء الاصطناعي)`}
                      >
                        {es.skill_name} (م{es.proficiency_level})
                      </span>
                    ))}
                    {(!emp.skills || emp.skills.length === 0) && (
                      <span style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>
                        {emp.cv_path ? 'لم يتم استخراج مهارات' : 'لا مهارات (ارفع سيرة ذاتية)'}
                      </span>
                    )}
                  </div>
                </td>
                <td>
                  <div className="actions">
                    {emp.cv_path && (
                      <a
                        href={`http://127.0.0.1:8000/${emp.cv_path}?t=${Date.now()}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn btn-outline btn-sm"
                      >
                        View CV
                      </a>
                    )}
                    <button
                      className="btn btn-danger btn-sm"
                      onClick={() => handleDeleteEmployee(emp.id, emp.user?.full_name)}
                    >
                      Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Create Employee Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => {
          setShowCreateModal(false);
          setCreateForm({ email: '', password: '', full_name: '', department: '' });
        }}
        title="Add New Employee"
        footer={
          <>
            <button className="btn btn-outline" onClick={() => setShowCreateModal(false)}>
              Cancel
            </button>
            <button className="btn btn-primary" onClick={handleCreateEmployee}>
              Create Employee
            </button>
          </>
        }
      >
        <div className="form-group">
          <label>Full Name *</label>
          <input
            type="text"
            className="form-control"
            value={createForm.full_name}
            onChange={(e) => setCreateForm({ ...createForm, full_name: e.target.value })}
            placeholder="Enter full name"
          />
        </div>
        <div className="form-group">
          <label>Email *</label>
          <input
            type="email"
            className="form-control"
            value={createForm.email}
            onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
            placeholder="Enter email address"
          />
        </div>
        <div className="form-group">
          <label>Password * (min 8 characters)</label>
          <input
            type="password"
            className="form-control"
            value={createForm.password}
            onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
            placeholder="At least 8 characters"
            minLength={8}
          />
        </div>
        <div className="form-group">
          <label>Department (Optional)</label>
          <input
            type="text"
            className="form-control"
            value={createForm.department}
            onChange={(e) => setCreateForm({ ...createForm, department: e.target.value })}
            placeholder="Enter department"
          />
        </div>
        <div className="form-group">
          <label>Upload CV (PDF/Word) *</label>
          <input
            type="file"
            className="form-control"
            onChange={(e) => setCreateForm({ ...createForm, cv_file: e.target.files[0] })}
            accept=".pdf,.doc,.docx"
          />
          <small className="text-muted">AI will automatically extract skills and assign the best matching job from the CV.</small>
        </div>
      </Modal>


    </div>
  );
}

export default AdminEmployees;
