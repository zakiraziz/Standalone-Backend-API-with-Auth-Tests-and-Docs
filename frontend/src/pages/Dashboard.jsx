import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function Dashboard() {
  const { user } = useAuth();
  const [notes, setNotes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;
    api.listNotes(0, 5)
      .then((data) => {
        if (mounted) setNotes(Array.isArray(data) ? data : []);
      })
      .catch((err) => {
        if (mounted) setError(err.message);
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => { mounted = false; };
  }, []);

  return (
    <div className="page">
      <div className="page-header">
        <h2>Welcome back, {user?.username}!</h2>
        <p>Here's what's happening with your notes.</p>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Total Notes</span>
          <span className="stat-value">{notes.length}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Recent Notes</span>
          <span className="stat-value">{notes.length > 0 ? Math.min(notes.length, 5) : 0}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Account</span>
          <span className="stat-value">{user?.username}</span>
        </div>
      </div>

      <div className="section">
        <div className="section-header">
          <h3>Recent Notes</h3>
          <Link to="/notes" className="link-button">View all</Link>
        </div>
        {loading ? (
          <div className="loading">Loading notes...</div>
        ) : error ? (
          <div className="alert alert-error" role="alert">{error}</div>
        ) : notes.length === 0 ? (
          <div className="empty-state">
            <p>No notes yet. Create your first note!</p>
            <Link to="/notes" className="btn btn-primary">Create note</Link>
          </div>
        ) : (
          <div className="note-grid">
            {notes.map((note) => (
              <Link key={note.id} to={`/notes/${note.id}`} className="note-card">
                <h4>{note.title}</h4>
                <p>{note.content?.slice(0, 100)}...</p>
                <small>{new Date(note.created_at).toLocaleDateString()}</small>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}