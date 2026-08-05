import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { api, ApiError } from '../api/client';

export default function Notes() {
  const [notes, setNotes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [skip, setSkip] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [creating, setCreating] = useState(false);
  const [search, setSearch] = useState('');

  const fetchNotes = useCallback(async (offset = 0) => {
    setLoading(true);
    setError('');
    try {
      const data = await api.listNotes(offset, 20);
      const list = Array.isArray(data) ? data : [];
      setNotes(list);
      setHasMore(list.length === 20);
      setSkip(offset);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchNotes(0);
  }, [fetchNotes]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setCreating(true);
    setError('');
    try {
      await api.createNote(title, content);
      setTitle('');
      setContent('');
      setShowCreate(false);
      await fetchNotes(0);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to create note');
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this note?')) return;
    try {
      await api.deleteNote(id);
      setNotes((prev) => prev.filter((n) => n.id !== id));
    } catch (err) {
      setError(err.message);
    }
  };

  const filteredNotes = search
    ? notes.filter((n) => n.title.toLowerCase().includes(search.toLowerCase()))
    : notes;

  return (
    <div className="page">
      <div className="page-header">
        <h2>Notes</h2>
        <button className="btn btn-primary" onClick={() => setShowCreate(!showCreate)}>
          {showCreate ? 'Cancel' : '+ New Note'}
        </button>
      </div>

      <div className="toolbar">
        <input
          type="search"
          placeholder="Search notes..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="search-input"
          aria-label="Search notes"
        />
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="note-form card">
          <div className="form-group">
            <label htmlFor="note-title">Title</label>
            <input
              id="note-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              maxLength={200}
            />
          </div>
          <div className="form-group">
            <label htmlFor="note-content">Content</label>
            <textarea
              id="note-content"
              value={content}
              onChange={(e) => setContent(e.target.value)}
              required
              rows={5}
              maxLength={5000}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={creating}>
            {creating ? 'Creating...' : 'Create Note'}
          </button>
        </form>
      )}

      {error && <div className="alert alert-error" role="alert">{error}</div>}

      {loading ? (
        <div className="loading">Loading notes...</div>
      ) : filteredNotes.length === 0 ? (
        <div className="empty-state">
          <p>{search ? 'No notes match your search.' : 'No notes yet. Create your first note!'}</p>
        </div>
      ) : (
        <>
          <div className="note-grid">
            {filteredNotes.map((note) => (
              <div key={note.id} className="note-card">
                <Link to={`/notes/${note.id}`} className="note-card-link">
                  <h4>{note.title}</h4>
                  <p>{note.content?.slice(0, 150)}</p>
                </Link>
                <div className="note-card-footer">
                  <small>{new Date(note.updated_at || note.created_at).toLocaleDateString()}</small>
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={() => handleDelete(note.id)}
                    aria-label={`Delete note ${note.title}`}
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
          <div className="pagination">
            <button
              className="btn btn-sm"
              disabled={skip === 0}
              onClick={() => fetchNotes(Math.max(0, skip - 20))}
            >
              ← Previous
            </button>
            <button
              className="btn btn-sm"
              disabled={!hasMore}
              onClick={() => fetchNotes(skip + 20)}
            >
              Next →
            </button>
          </div>
        </>
      )}
    </div>
  );
}