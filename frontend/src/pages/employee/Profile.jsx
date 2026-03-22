import { useState, useEffect } from 'react';
import { employeesAPI, analyticsAPI } from '../../services/api';
import { SkillLevel, Loading } from '../../components/Common';

function EmployeeProfile() {
  const [profile, setProfile] = useState(null);
  const [skillGaps, setSkillGaps] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadProfile();
  }, []);

  const loadProfile = async () => {
    try {
      const [profileRes, gapsRes] = await Promise.all([
        employeesAPI.getMe(),
        analyticsAPI.getMySkillGaps()
      ]);
      setProfile(profileRes.data);
      setSkillGaps(gapsRes.data);
    } catch (err) {
      console.error('Error loading profile:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>My Profile</h1>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>Personal Information</h3>
          
          <div style={{ marginBottom: '1rem' }}>
            <label style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>Full Name</label>
            <p style={{ fontSize: '1.1rem', fontWeight: '500' }}>{profile?.user?.full_name}</p>
          </div>
          
          <div style={{ marginBottom: '1rem' }}>
            <label style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>Email</label>
            <p>{profile?.user?.email}</p>
          </div>
          
          <div style={{ marginBottom: '1rem' }}>
            <label style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>Employee Code</label>
            <p>{profile?.employee_code}</p>
          </div>
          
          <div style={{ marginBottom: '1rem' }}>
            <label style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>Department</label>
            <p>{profile?.department || 'Not assigned'}</p>
          </div>
          
          <div>
            <label style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>Hire Date</label>
            <p>{new Date(profile?.hire_date).toLocaleDateString()}</p>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>Current Job</h3>
          
          {profile?.job ? (
            <>
              <div style={{ marginBottom: '1rem' }}>
                <label style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>Job Title</label>
                <p style={{ fontSize: '1.1rem', fontWeight: '500' }}>{profile.job.title}</p>
              </div>
              
              <div style={{ marginBottom: '1rem' }}>
                <label style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>Description</label>
                <p>{profile.job.description || 'No description'}</p>
              </div>
              
              <div>
                <label style={{ color: 'var(--text-light)', fontSize: '0.875rem' }}>Department</label>
                <p>{profile.job.department}</p>
              </div>
            </>
          ) : (
            <p style={{ color: 'var(--text-light)' }}>No job assigned yet.</p>
          )}
        </div>
      </div>

      <div className="card" style={{ marginTop: '1rem' }}>
        <h3 className="card-title" style={{ marginBottom: '1rem' }}>My Skills (from CV)</h3>
        
        {profile?.skills && profile.skills.length > 0 ? (
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Skill</th>
                  <th>Proficiency Level</th>
                </tr>
              </thead>
              <tbody>
                {profile.skills.map((skill) => (
                  <tr key={skill.id}>
                    <td>
                      <strong>{skill.skill_name}</strong>
                    </td>
                    <td><SkillLevel level={skill.proficiency_level} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{ color: 'var(--text-light)' }}>No skills extracted from CV yet.</p>
        )}
      </div>

      {skillGaps?.gaps?.length > 0 && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>Skill Gaps Analysis</h3>
          <p style={{ marginBottom: '1rem', color: 'var(--text-light)' }}>
            These skills are required for your current job but need improvement.
          </p>
          
          {skillGaps.gaps.map((gap, i) => (
            <div key={i} className="skill-gap-card">
              <div className="skill-gap-info">
                <h4>{gap.skill_name}</h4>
                <div className="skill-gap-levels">
                  <span>Current: <SkillLevel level={gap.current_level} /></span>
                  <span style={{ margin: '0 1rem' }}>|</span>
                  <span>Required: <SkillLevel level={gap.required_level} /></span>
                </div>
              </div>
              <span className="badge badge-warning">Gap: {gap.gap} levels</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default EmployeeProfile;
