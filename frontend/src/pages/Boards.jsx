import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';

export default function Boards() {
  const [notes, setNotes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;
    api.listNotes(0, 100)
      .then((data) => { if (mounted) setNotes(Array.isArray(data) ? data : []); })
      .catch((err) => { if (mounted) setError(err.message); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, []);

  // Group notes by first letter for board-like organization
  const groups = notes.reduce((acc, note) => {
    const key = (note.title?.[0] || '?').toUpperCase();
    if (!acc[key]) acc[key] = [];
    acc[key].push(note);
    return acc;
  }, {});

  const sortedKeys = Object.keys(groups).sort();

  return (
    <div className="page">
      <div className="page-header">
        <h2>Boards</h2>
        <p>Organize your notes by category</p>
      </div>

      {error && <div className="alert alert-error" role="alert">{error}</div>}

      {loading ? (
        <div className="loading">Loading boards...</div>
      ) : notes.length === 0 ? (
        <div className="empty-state">
          <p>No notes to organize yet.</p>
          <Link to="/notes" className="btn btn-primary">Create notes</Link>
        </div>
      ) : (
        <div className="boards-grid">
          {sortedKeys.map((key) => (
            <div key={key} className="board-column">
              <h3 className="board-title">{key}</h3>
              <div className="board-cards">
                {groups[key].map((note) => (
                  <Link key={note.id} to={`/notes/${note.id}`} className="board-card">
                    <h4>{note.title}</h4>
                    <p>{note.content?.slice(0, 80)}</p>
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}