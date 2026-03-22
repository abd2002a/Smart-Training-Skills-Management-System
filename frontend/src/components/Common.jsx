export function SkillLevel({ level, max = 5 }) {
  return (
    <div className="skill-level">
      {Array.from({ length: max }, (_, i) => (
        <div 
          key={i} 
          className={`skill-dot ${i < level ? 'filled' : ''}`}
          title={`Level ${i + 1}`}
        />
      ))}
    </div>
  );
}

export function StatusBadge({ status }) {
  const statusConfig = {
    requested: { class: 'badge-info', label: 'Requested' },
    eligible: { class: 'badge-success', label: 'Eligible' },
    not_eligible: { class: 'badge-danger', label: 'Not Eligible' },
    approved: { class: 'badge-success', label: 'Approved' },
    rejected: { class: 'badge-danger', label: 'Rejected' },
    in_progress: { class: 'badge-warning', label: 'In Progress' },
    finished: { class: 'badge-secondary', label: 'Finished' }
  };

  const config = statusConfig[status] || { class: 'badge-secondary', label: status };

  return <span className={`badge ${config.class}`}>{config.label}</span>;
}

export function Modal({ isOpen, onClose, title, children, footer }) {
  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{title}</h3>
          <button className="btn btn-outline btn-sm" onClick={onClose}>X</button>
        </div>
        <div className="modal-body">
          {children}
        </div>
        {footer && (
          <div className="modal-footer">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}

export function Loading() {
  return (
    <div className="loading">
      <div className="spinner"></div>
    </div>
  );
}

export function EmptyState({ title, message }) {
  return (
    <div className="empty-state">
      <h3>{title}</h3>
      <p>{message}</p>
    </div>
  );
}

export function Alert({ type = 'info', children, onClose }) {
  return (
    <div className={`alert alert-${type}`}>
      {children}
      {onClose && (
        <button onClick={onClose} style={{ float: 'right', background: 'none', border: 'none', cursor: 'pointer' }}>
          X
        </button>
      )}
    </div>
  );
}
