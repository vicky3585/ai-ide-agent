import React from 'react';

interface Snapshot {
  id: string;
  name: string;
  timestamp: Date;
  description: string;
  state?: any;
}

interface SnapshotsViewProps {
  snapshots: Snapshot[];
  currentSnapshotId?: string;
  onRestore: (snapshotId: string) => void;
  onCreate: (name: string, description: string) => void;
  onDelete: (snapshotId: string) => void;
}

const SnapshotsView: React.FC<SnapshotsViewProps> = ({
  snapshots,
  currentSnapshotId,
  onRestore,
  onCreate,
  onDelete
}) => {
  const [showCreateForm, setShowCreateForm] = React.useState(false);
  const [newName, setNewName] = React.useState('');
  const [newDescription, setNewDescription] = React.useState('');

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    if (newName.trim()) {
      onCreate(newName.trim(), newDescription.trim());
      setNewName('');
      setNewDescription('');
      setShowCreateForm(false);
    }
  };

  return (
    <div className="snapshots-view">
      <div className="snapshots-header">
        <h3>Checkpoints</h3>
        <button 
          className="btn-create-snapshot"
          onClick={() => setShowCreateForm(!showCreateForm)}
        >
          {showCreateForm ? 'Cancel' : '+ Create Checkpoint'}
        </button>
      </div>

      {showCreateForm && (
        <form className="create-snapshot-form" onSubmit={handleCreate}>
          <input
            type="text"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="Checkpoint name..."
            className="input-snapshot-name"
            autoFocus
          />
          <textarea
            value={newDescription}
            onChange={(e) => setNewDescription(e.target.value)}
            placeholder="Description (optional)..."
            className="input-snapshot-desc"
            rows={2}
          />
          <button type="submit" className="btn-save-snapshot">
            Save Checkpoint
          </button>
        </form>
      )}

      <div className="snapshots-list">
        {snapshots.length === 0 ? (
          <div className="snapshots-empty">
            No checkpoints yet. Create one to save current state.
          </div>
        ) : (
          snapshots.map((snapshot) => (
            <div 
              key={snapshot.id} 
              className={`snapshot-item ${snapshot.id === currentSnapshotId ? 'active' : ''}`}
            >
              <div className="snapshot-info">
                <div className="snapshot-name">
                  {snapshot.id === currentSnapshotId && '🔵 '}
                  {snapshot.name}
                </div>
                <div className="snapshot-time">
                  {snapshot.timestamp.toLocaleString()}
                </div>
                {snapshot.description && (
                  <div className="snapshot-description">
                    {snapshot.description}
                  </div>
                )}
              </div>
              <div className="snapshot-actions">
                {snapshot.id !== currentSnapshotId && (
                  <button
                    className="btn-restore"
                    onClick={() => onRestore(snapshot.id)}
                    title="Restore this checkpoint"
                  >
                    ↻ Restore
                  </button>
                )}
                <button
                  className="btn-delete"
                  onClick={() => onDelete(snapshot.id)}
                  title="Delete this checkpoint"
                >
                  🗑️
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default SnapshotsView;
