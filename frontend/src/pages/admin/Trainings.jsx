import { useState, useEffect } from 'react';
import { trainingsAPI } from '../../services/api';
import { SkillLevel, Loading, Modal, Alert } from '../../components/Common';

function AdminTrainings() {
  const [trainings, setTrainings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState(null);
  
  const [showCreateModal, setShowCreateModal] = useState(false);
  
  const [form, setForm] = useState({
    title: '',
    description: '',
    instructor: '',
    max_participants: 20,
    start_date: '',
    end_date: '',
    skills: []
  });
  const [skillForm, setSkillForm] = useState({ skill_name: '', skill_level_gain: 1, skill_description: '', skill_category: '' });
  const [newTrainingSkills, setNewTrainingSkills] = useState([]);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const trainingsRes = await trainingsAPI.getAll();
      setTrainings(trainingsRes.data);
    } catch (err) {
      console.error('Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    if (!form.title || !form.start_date || !form.end_date) return;
    
    try {
      // Include skills in the form data
      const formData = {
        ...form,
        skills: newTrainingSkills
      };
      
      await trainingsAPI.create(formData);
      setMessage({ type: 'success', text: 'Training created successfully.' });
      setShowCreateModal(false);
      setForm({
        title: '',
        description: '',
        instructor: '',
        max_participants: 20,
        start_date: '',
        end_date: '',
        skills: []
      });
      setNewTrainingSkills([]);
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to create training.' });
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Delete this training?')) return;
    
    try {
      await trainingsAPI.delete(id);
      setMessage({ type: 'success', text: 'Training deleted.' });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to delete training.' });
    }
  };

  const handleToggleActive = async (training) => {
    try {
      await trainingsAPI.update(training.id, { is_active: !training.is_active });
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to update training.' });
    }
  };

  const handleRemoveSkill = async (trainingId, skillId) => {
    try {
      await trainingsAPI.removeSkill(trainingId, skillId);
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to remove skill.' });
    }
  };

  const handleAddNewTrainingSkill = () => {
    if (!skillForm.skill_name.trim()) return;
    
    const skillName = skillForm.skill_name.trim();
    const skillLevel = parseInt(skillForm.skill_level_gain);
    const skillDescription = skillForm.skill_description.trim();
    const skillCategory = skillForm.skill_category.trim();
    
    // Check if skill already added
    if (newTrainingSkills.some(s => s.skill_name.toLowerCase() === skillName.toLowerCase())) {
      setMessage({ type: 'error', text: 'Skill already added to this training.' });
      return;
    }
    
    setNewTrainingSkills([
      ...newTrainingSkills,
      { 
        skill_name: skillName, 
        skill_level_gain: skillLevel,
        skill_description: skillDescription,
        skill_category: skillCategory
      }
    ]);
    
    setSkillForm({ skill_name: '', skill_level_gain: 1, skill_description: '', skill_category: '' });
  };

  const handleRemoveNewTrainingSkill = (skillName) => {
    setNewTrainingSkills(newTrainingSkills.filter(s => s.skill_name !== skillName));
  };

  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>Training Management</h1>
        <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
          Create Training
        </button>
      </div>

      {message && (
        <Alert type={message.type} onClose={() => setMessage(null)}>
          {message.text}
        </Alert>
      )}

      <div className="grid-2">
        {trainings.map(training => (
          <div key={training.id} className="card">
            <div className="card-header">
              <h3 className="card-title">{training.title}</h3>
              <span className={`badge ${training.is_active ? 'badge-success' : 'badge-secondary'}`}>
                {training.is_active ? 'Active' : 'Inactive'}
              </span>
            </div>
            
            <p style={{ color: 'var(--text-light)', marginBottom: '1rem' }}>
              {training.description || 'No description'}
            </p>
            
            <div style={{ fontSize: '0.875rem', marginBottom: '1rem' }}>
              <p><strong>Instructor:</strong> {training.instructor || 'TBD'}</p>
              <p><strong>Dates:</strong> {training.start_date} to {training.end_date}</p>
              <p><strong>Max Participants:</strong> {training.max_participants}</p>
            </div>
            
            <div style={{ marginBottom: '1rem' }}>
              <strong style={{ fontSize: '0.875rem' }}>Skills Provided:</strong>
              {training.skills_info?.length > 0 ? (
                <div style={{ marginTop: '0.5rem' }}>
                  {training.skills_info.map(skill => (
                    <div 
                      key={skill.id}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '0.5rem',
                        background: 'var(--background)',
                        borderRadius: '4px',
                        marginBottom: '0.25rem'
                      }}
                    >
                      <div>
                        <span>{skill.name}</span>
                        {skill.description && (
                          <p style={{ fontSize: '0.75rem', color: 'var(--text-light)', margin: '0.25rem 0 0 0' }}>
                            {skill.description}
                          </p>
                        )}
                        {skill.category && (
                          <span style={{ fontSize: '0.75rem', color: 'var(--text-light)', fontStyle: 'italic' }}>
                            Category: {skill.category}
                          </span>
                        )}
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span className="badge badge-success">+{training.training_skills.find(ts => ts.skill_id === skill.id)?.skill_level_gain || 1}</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p style={{ color: 'var(--text-light)', fontSize: '0.875rem', marginTop: '0.5rem' }}>
                  No skills assigned
                </p>
              )}
            </div>
            
            <div className="actions">
              <button
                className={`btn btn-sm ${training.is_active ? 'btn-secondary' : 'btn-success'}`}
                onClick={() => handleToggleActive(training)}
              >
                {training.is_active ? 'Deactivate' : 'Activate'}
              </button>
              <button
                className="btn btn-danger btn-sm"
                onClick={() => handleDelete(training.id)}
              >
                Delete
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Create Training Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Create New Training"
        footer={
          <>
            <button className="btn btn-outline" onClick={() => setShowCreateModal(false)}>Cancel</button>
            <button className="btn btn-primary" onClick={handleCreate}>Create</button>
          </>
        }
      >
        <div className="form-group">
          <label>Title *</label>
          <input
            type="text"
            className="form-control"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
          />
        </div>
        <div className="form-group">
          <label>Description</label>
          <textarea
            className="form-control"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            rows="3"
          />
        </div>
        <div className="form-group">
          <label>Instructor</label>
          <input
            type="text"
            className="form-control"
            value={form.instructor}
            onChange={(e) => setForm({ ...form, instructor: e.target.value })}
          />
        </div>
        <div className="form-group">
          <label>Max Participants</label>
          <input
            type="number"
            className="form-control"
            value={form.max_participants}
            onChange={(e) => setForm({ ...form, max_participants: parseInt(e.target.value) })}
          />
        </div>
        <div className="grid-2">
          <div className="form-group">
            <label>Start Date *</label>
            <input
              type="date"
              className="form-control"
              value={form.start_date}
              onChange={(e) => setForm({ ...form, start_date: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label>End Date *</label>
            <input
              type="date"
              className="form-control"
              value={form.end_date}
              onChange={(e) => setForm({ ...form, end_date: e.target.value })}
            />
          </div>
        </div>
        
        {/* Skills Section */}
        <div className="form-group">
          <label>Required Skills</label>
          <div style={{ marginBottom: '1rem' }}>
            {newTrainingSkills.length > 0 ? (
              <div>
                {newTrainingSkills.map((skill, index) => (
                  <div 
                    key={index}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '0.5rem',
                      background: 'var(--background)',
                      borderRadius: '4px',
                      marginBottom: '0.25rem'
                    }}
                  >
                    <span>{skill.skill_name}</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span className="badge badge-success">+{skill.skill_level_gain}</span>
                      <button
                        className="btn btn-outline btn-sm"
                        onClick={() => handleRemoveNewTrainingSkill(skill.skill_id)}
                        style={{ padding: '0.125rem 0.5rem' }}
                      >
                        X
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>
                No skills assigned yet
              </p>
            )}
          </div>
          
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'end' }}>
              <div style={{ flex: 1 }}>
                <input
                  type="text"
                  className="form-control"
                  placeholder="Enter skill name"
                  value={skillForm.skill_name}
                  onChange={(e) => setSkillForm({ ...skillForm, skill_name: e.target.value })}
                />
              </div>
              <div style={{ width: '120px' }}>
                <select
                  className="form-control"
                  value={skillForm.skill_level_gain}
                  onChange={(e) => setSkillForm({ ...skillForm, skill_level_gain: e.target.value })}
                >
                  {[1, 2, 3, 4, 5].map(level => (
                    <option key={level} value={level}>+{level} Level</option>
                  ))}
                </select>
              </div>
            </div>
            
            <div className="grid-2">
              <div className="form-group">
                <label>Skill Description (Optional)</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="Enter skill description"
                  value={skillForm.skill_description}
                  onChange={(e) => setSkillForm({ ...skillForm, skill_description: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label>Skill Category (Optional)</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="Enter skill category"
                  value={skillForm.skill_category}
                  onChange={(e) => setSkillForm({ ...skillForm, skill_category: e.target.value })}
                />
              </div>
            </div>
            
            <button
              className="btn btn-primary"
              onClick={handleAddNewTrainingSkill}
              disabled={!skillForm.skill_name.trim()}
            >
              Add Skill
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default AdminTrainings;
