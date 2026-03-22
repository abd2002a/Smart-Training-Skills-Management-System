import { useState, useEffect } from 'react';
import { analyticsAPI, employeesAPI, trainingsAPI } from '../../services/api';
import { Loading, SkillLevel } from '../../components/Common';

function AdminAnalytics() {
  const [report, setReport] = useState(null);
  const [trainings, setTrainings] = useState([]);
  const [selectedTraining, setSelectedTraining] = useState(null);
  const [trainingMatches, setTrainingMatches] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingTraining, setLoadingTraining] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [reportRes, trainingsRes] = await Promise.all([
        analyticsAPI.getOrgReport(),
        trainingsAPI.getAll()
      ]);
      setReport(reportRes.data);
      setTrainings(trainingsRes.data);
    } catch (err) {
      console.error('Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectTraining = async (training) => {
    setSelectedTraining(training);
    setTrainingMatches(null);
    setLoadingTraining(true);
    try {
      const res = await analyticsAPI.getTrainingMatches(training.id);
      setTrainingMatches(res.data);
    } catch (err) {
      console.error('Error loading training matches:', err);
    } finally {
      setLoadingTraining(false);
    }
  };

  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>AI Analytics & Reports</h1>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <h3>Total Employees</h3>
          <div className="value">{report?.total_employees || 0}</div>
        </div>
        <div className="stat-card">
          <h3>Employees with Gaps</h3>
          <div className="value">{report?.employees_with_gaps || 0}</div>
        </div>
        <div className="stat-card">
          <h3>Gap Percentage</h3>
          <div className="value">{report?.gap_percentage || 0}%</div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '1rem' }}>
        <h3 className="card-title" style={{ marginBottom: '1rem' }}>Organization Summary</h3>
        <div style={{ padding: '1rem', background: 'var(--background)', borderRadius: '6px' }}>
          <p>{report?.summary || 'No summary available.'}</p>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>
            Most Common Skill Gaps (Organization)
          </h3>

          {report?.most_common_gaps?.length > 0 ? (
            <div>
              {report.most_common_gaps.map((gap, i) => (
                <div
                  key={gap.skill_id ? `skill-${gap.skill_id}` : `gap-${i}-${gap.skill_name}`}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    padding: '0.75rem',
                    background: i % 2 === 0 ? 'var(--background)' : 'transparent',
                    borderRadius: '4px'
                  }}
                >
                  <div>
                    <strong>{gap.skill_name}</strong>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                    <div className="progress-bar" style={{ width: '100px' }}>
                      <div
                        className="fill"
                        style={{
                          width: `${(gap.employees_lacking / report.total_employees) * 100}%`,
                          background: 'var(--warning)'
                        }}
                      />
                    </div>
                    <span className="badge badge-warning">
                      {gap.employees_lacking} employees
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: 'var(--text-light)' }}>No skill gaps identified.</p>
          )}
        </div>


        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>Analyze Training</h3>

          <div className="form-group">
            <label>Select Training Course</label>
            <select
              className="form-control"
              value={selectedTraining?.id || ''}
              onChange={(e) => {
                const val = e.target.value;
                if (!val) {
                  setSelectedTraining(null);
                  setTrainingMatches(null);
                  return;
                }
                const tr = trainings.find(t => t.id === parseInt(val));
                if (tr) handleSelectTraining(tr);
              }}
            >
              <option value="">Choose a training course...</option>
              {trainings.map(tr => (
                <option key={tr.id} value={tr.id}>
                  {tr.title}
                </option>
              ))}
            </select>
          </div>

          {loadingTraining ? (
            <Loading />
          ) : trainingMatches && selectedTraining ? (
            <div style={{ marginTop: '1rem' }}>
              <div style={{ padding: '1rem', background: 'var(--background)', borderRadius: '6px', marginBottom: '1rem' }}>
                <p><strong>Training:</strong> {trainingMatches.training_title}</p>
                <p><strong>Required Skills:</strong> {trainingMatches.required_skills?.join(', ') || 'None'}</p>
                <p><strong>Eligible Employees:</strong> {trainingMatches.matched_employees?.length || 0}</p>
              </div>

              {trainingMatches.matched_employees?.length > 0 ? (
                <div>
                  <h4 style={{ marginBottom: '0.75rem' }}>✅ Eligible Employees</h4>
                  {trainingMatches.matched_employees.map(emp => (
                    <div
                      key={emp.employee_id}
                      style={{
                        padding: '0.75rem',
                        background: 'var(--background)',
                        borderRadius: '6px',
                        marginBottom: '0.5rem',
                        borderLeft: '4px solid var(--success)'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div>
                          <strong>{emp.employee_name}</strong>
                          <span style={{ marginLeft: '0.5rem', fontSize: '0.8rem', color: 'var(--text-light)' }}>({emp.employee_code})</span>
                        </div>
                        <span className="badge badge-success">
                          {Math.round(emp.match_score * 100)}% Match
                        </span>
                      </div>
                      {emp.matched_skills?.length > 0 && (
                        <p style={{ fontSize: '0.8rem', color: 'var(--text-light)', marginTop: '0.4rem' }}>
                          Skills: {emp.matched_skills.join(', ')}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p style={{ color: 'var(--text-light)', marginTop: '1rem' }}>No eligible employees found for this training.</p>
              )}
            </div>
          ) : (
            <p style={{ color: 'var(--text-light)', marginTop: '1rem' }}>
              Select a training course to view eligible employees.
            </p>
          )}
        </div>
      </div>


      <div className="card" style={{ marginTop: '1rem' }}>
        <h3 className="card-title" style={{ marginBottom: '1rem' }}>AI-Powered Insights</h3>
        <div style={{ padding: '1rem', background: 'var(--background)', borderRadius: '6px' }}>
          <p style={{ marginBottom: '1rem' }}>
            <strong>How AI Analysis Works:</strong>
          </p>
          <ul style={{ paddingLeft: '1.5rem', color: 'var(--text-light)' }}>
            <li style={{ marginBottom: '0.5rem' }}>
              The AI automatically extracts skills and levels from uploaded employee CVs.
            </li>
            <li style={{ marginBottom: '0.5rem' }}>
              The AI compares these extracted skills with the skills provided by available training courses.
            </li>
            <li style={{ marginBottom: '0.5rem' }}>
              Skill gaps are identified where the employee's level is below the required level.
            </li>
            <li style={{ marginBottom: '0.5rem' }}>
              Training recommendations are made based on which courses provide skills the employee lacks or has at a low level.
            </li>
            <li style={{ marginBottom: '0.5rem' }}>
              When an employee requests training, the AI evaluates their eligibility and provides a score.
            </li>
            <li>
              All AI decisions are based solely on database data - no information is invented.
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
}

export default AdminAnalytics;
