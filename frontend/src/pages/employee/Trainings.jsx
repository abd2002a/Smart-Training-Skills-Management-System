import { useState, useEffect } from 'react';
import { trainingsAPI, analyticsAPI } from '../../services/api';
import { SkillLevel, Loading, Modal, Alert } from '../../components/Common';

function EmployeeTrainings() {
  const [trainings, setTrainings] = useState([]);
  const [myRequests, setMyRequests] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedTraining, setSelectedTraining] = useState(null);
  const [requesting, setRequesting] = useState(false);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [trainingsRes, requestsRes, gapsRes] = await Promise.all([
        trainingsAPI.getActive(),
        trainingsAPI.getMyRequests(),
        analyticsAPI.getMySkillGaps()
      ]);
      setTrainings(trainingsRes.data);
      setMyRequests(requestsRes.data);
      setRecommendations(gapsRes.data?.recommendations || []);
    } catch (err) {
      console.error('Error loading trainings:', err);
    } finally {
      setLoading(false);
    }
  };

  const hasRequested = (trainingId) => {
    return myRequests.some(r => r.training_id === trainingId);
  };

  const recommendationMap = new Map(
    (recommendations || []).map((rec) => [rec.training_id, rec])
  );
  const recommendedTrainings = trainings.filter((t) =>
    recommendationMap.has(t.id)
  );

  const handleRequest = async () => {
    if (!selectedTraining) return;
    
    setRequesting(true);
    try {
      await trainingsAPI.createRequest(selectedTraining.id);
      setMessage({ type: 'success', text: 'Training request submitted successfully! The AI will evaluate your eligibility.' });
      setSelectedTraining(null);
      loadData();
    } catch (err) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to submit request.' });
    } finally {
      setRequesting(false);
    }
  };

  if (loading) return <Loading />;

  return (
    <div>
      <div className="header">
        <h1>Training Catalog</h1>
      </div>

      {message && (
        <Alert type={message.type} onClose={() => setMessage(null)}>
          {message.text}
        </Alert>
      )}

      {recommendedTrainings.length > 0 && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>
            Recommended for You (AI)
          </h3>
          <div className="grid-2">
            {recommendedTrainings.map((training) => {
              const rec = recommendationMap.get(training.id);
              return (
                <div key={training.id} className="card" style={{ marginBottom: 0 }}>
                  <div className="card-header">
                    <h3 className="card-title">{training.title}</h3>
                    <span className="badge badge-success">Recommended</span>
                  </div>
                  <p
                    style={{
                      color: 'var(--text-light)',
                      marginBottom: '0.75rem',
                      fontSize: '0.875rem'
                    }}
                  >
                    {training.description || 'No description available.'}
                  </p>
                  {rec?.addresses_skills?.length > 0 && (
                    <p style={{ fontSize: '0.8rem', color: 'var(--text-light)' }}>
                      <strong>Why:</strong> {rec.addresses_skills.join(', ')}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {recommendedTrainings.length === 0 ? (
        <div className="empty-state">
          <h3>No Recommended Trainings</h3>
          <p>
            There are currently no training courses that match your existing skills and gaps.
            Once your skills match a course, AI recommendations will appear here.
          </p>
        </div>
      ) : (
        <div className="grid-2">
          {recommendedTrainings.map(training => (
            <div key={training.id} className="card">
              <div className="card-header">
                <h3 className="card-title">{training.title}</h3>
                {recommendationMap.has(training.id) && (
                  <span className="badge badge-success" style={{ marginRight: '0.5rem' }}>
                    Recommended
                  </span>
                )}
                {hasRequested(training.id) ? (
                  <span className="badge badge-info">Requested</span>
                ) : (
                  <button 
                    className="btn btn-primary btn-sm"
                    onClick={() => setSelectedTraining(training)}
                  >
                    Request
                  </button>
                )}
              </div>
              
              <p style={{ color: 'var(--text-light)', marginBottom: '1rem' }}>
                {training.description || 'No description available.'}
              </p>
              
              <div style={{ fontSize: '0.875rem', marginBottom: '1rem' }}>
                <p><strong>Instructor:</strong> {training.instructor || 'TBD'}</p>
                <p><strong>Dates:</strong> {training.start_date} to {training.end_date}</p>
                <p><strong>Max Participants:</strong> {training.max_participants}</p>
              </div>
              
              {training.training_skills?.length > 0 && (
                <div>
                  <strong style={{ fontSize: '0.875rem' }}>Skills You'll Gain:</strong>
                  <div style={{ marginTop: '0.5rem' }}>
                    {training.training_skills.map(ts => (
                      <div key={ts.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.5rem 0', borderBottom: '1px solid var(--border)' }}>
                        <span>{ts.skill?.name}</span>
                        <span className="badge badge-success">+{ts.skill_level_gain} level</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      <Modal
        isOpen={!!selectedTraining}
        onClose={() => setSelectedTraining(null)}
        title="Request Training"
        footer={
          <>
            <button className="btn btn-outline" onClick={() => setSelectedTraining(null)}>
              Cancel
            </button>
            <button className="btn btn-primary" onClick={handleRequest} disabled={requesting}>
              {requesting ? 'Submitting...' : 'Submit Request'}
            </button>
          </>
        }
      >
        {selectedTraining && (
          <div>
            <p style={{ marginBottom: '1rem' }}>
              You are about to request enrollment in:
            </p>
            <h3 style={{ marginBottom: '1rem' }}>{selectedTraining.title}</h3>
            <p style={{ color: 'var(--text-light)', marginBottom: '1rem' }}>
              {selectedTraining.description}
            </p>
            <p style={{ fontSize: '0.875rem' }}>
              <strong>Dates:</strong> {selectedTraining.start_date} to {selectedTraining.end_date}
            </p>
            
            <div style={{ marginTop: '1rem', padding: '1rem', background: 'var(--background)', borderRadius: '6px' }}>
              <p style={{ fontSize: '0.875rem' }}>
                <strong>Note:</strong> After submitting, our AI system will evaluate your eligibility based on your current skills, job requirements, and skill gaps. You will be notified of the result.
              </p>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

export default EmployeeTrainings;
