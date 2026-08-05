import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { api, ApiError } from '../api/client';

export default function NoteDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [note, setNote] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let mounted = true;
    api.getNote(id)
      .then((data) => {
        if (mounted) {
          setNote(data);
          setTitle(data.title);
          setContent(data.content || '');
        }
      })
      .catch((err) => { if (mounted) setError(err.message); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, [id]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      const updated = await api.updateNote(id, { title, content });
      setNote(updated);
      setEditing(false);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to save note');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Delete this note?')) return;
    try {
      await api.deleteNote(id);
      navigate('/notes');
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) return <div className="loading">Loading note...</div>;
  if (error && !note) return <div className="alert alert-error" role="alert">{error}</div>;
  if (!note) return <div className="empty-state">Note not found. <Link to="/notes">Back to notes</Link></div>;

  return (
    <div className="page">
      <div className="page-header">
        <Link to="/notes" className="link-button">← Back to notes</Link>
        <div className="header-actions">
          <button className="btn" onClick={() => { setEditing(!editing); if (!editing) { setTitle(note.title); setContent(note.content || ''); } }}>
            {editing ? 'Cancel' : 'Edit'}
          </button>
          <button className="btn btn-danger" onClick={handleDelete}>Delete</button>
        </div>
      </div>

      {error && <div className="alert alert-error" role="alert">{error}</div>}

      {editing ? (
        <form onSubmit={handleSave} className="card note-form">
          <div className="form-group">
            <label htmlFor="edit-title">Title</label>
            <input id="edit-title" type="text" value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} />
          </div>
          <div className="form-group">
            <label htmlFor="edit-content">Content</label>
            <textarea id="edit-content" value={content} onChange={(e) => setContent(e.target.value)} required rows={10} maxLength={5000} />
          </div>
          <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Saving...' : 'Save changes'}</button>
        </form>
      ) : (
        <article className="card note-detail">
          <h2>{note.title}</h2>
          <p className="note-meta">Updated {new Date(note.updated_at || note.created_at).toLocaleString()}</p>
          <div className="note-content">{note.content}</div>
        </article>
      )}
    </div>
  );
}