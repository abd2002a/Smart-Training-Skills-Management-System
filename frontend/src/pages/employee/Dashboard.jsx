import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { employeesAPI, analyticsAPI, trainingsAPI } from '../../services/api';
import { SkillLevel, Loading, StatusBadge } from '../../components/Common';

function EmployeeDashboard() {
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [skillGaps, setSkillGaps] = useState(null);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [profileRes, gapsRes, requestsRes] = await Promise.all([
        employeesAPI.getMe(),
        analyticsAPI.getMySkillGaps(),
        trainingsAPI.getMyRequests()
      ]);
      setProfile(profileRes.data);
      setSkillGaps(gapsRes.data);
      setRequests(requestsRes.data);
    } catch (err) {
      console.error('Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>Welcome, {user?.full_name}</h1>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <h3>My Skills</h3>
          <div className="value">{profile?.skills ? profile.skills.length : 0}</div>
        </div>
        <div className="stat-card">
          <h3>Skill Gaps</h3>
          <div className="value">{skillGaps?.gaps?.length || 0}</div>
        </div>
        <div className="stat-card">
          <h3>Training Requests</h3>
          <div className="value">{requests.length}</div>
        </div>
        <div className="stat-card">
          <h3>Current Job</h3>
          <div className="value" style={{ fontSize: '1rem' }}>
            {profile?.job?.title || 'Not Assigned'}
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">My Current Skills (from CV)</h3>
            <Link to="/employee/profile" className="btn btn-outline btn-sm">View All</Link>
          </div>
          
          {profile?.skills && profile.skills.length > 0 ? (
            <table>
              <thead>
                <tr>
                  <th>Skill</th>
                  <th>Level</th>
                </tr>
              </thead>
              <tbody>
                {profile.skills.slice(0, 5).map((skill) => (
                  <tr key={skill.id}>
                    <td>{skill.skill_name}</td>
                    <td><SkillLevel level={skill.proficiency_level} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p style={{ color: 'var(--text-light)', padding: '1rem 0' }}>
              No skills extracted from CV yet.
            </p>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Skill Gaps</h3>
          </div>
          
          {skillGaps?.gaps?.length > 0 ? (
            <div>
              {skillGaps.gaps.slice(0, 5).map((gap, i) => (
                <div key={i} className="skill-gap-card">
                  <div className="skill-gap-info">
                    <h4>{gap.skill_name}</h4>
                    <div className="skill-gap-levels">
                      Current: {gap.current_level} | Required: {gap.required_level}
                    </div>
                  </div>
                  <span className="badge badge-warning">Gap: {gap.gap}</span>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: 'var(--text-light)', padding: '1rem 0' }}>
              {skillGaps?.has_job === false 
                ? 'No job assigned to analyze skill gaps.'
                : 'No skill gaps identified. Great job!'}
            </p>
          )}
        </div>
      </div>

      {skillGaps?.recommendations?.length > 0 && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <div className="card-header">
            <h3 className="card-title">Recommended Trainings</h3>
            <Link to="/employee/trainings" className="btn btn-primary btn-sm">Browse All</Link>
          </div>
          
          <table>
            <thead>
              <tr>
                <th>Training</th>
                <th>Addresses Skills</th>
                <th>Date</th>
              </tr>
            </thead>
            <tbody>
              {skillGaps.recommendations.slice(0, 5).map(rec => (
                <tr key={rec.training_id}>
                  <td><strong>{rec.training_title}</strong></td>
                  <td>{rec.addresses_skills.join(', ')}</td>
                  <td>{rec.start_date}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {requests.length > 0 && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <div className="card-header">
            <h3 className="card-title">Recent Training Requests</h3>
            <Link to="/employee/my-requests" className="btn btn-outline btn-sm">View All</Link>
          </div>
          
          <table>
            <thead>
              <tr>
                <th>Training</th>
                <th>Status</th>
                <th>Requested</th>
              </tr>
            </thead>
            <tbody>
              {requests.slice(0, 5).map(req => (
                <tr key={req.id}>
                  <td>{req.training?.title}</td>
                  <td><StatusBadge status={req.status} /></td>
                  <td>{new Date(req.requested_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default EmployeeDashboard;
