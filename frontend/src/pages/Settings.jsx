import { useState } from 'react';
import { useAuth } from '../context/AuthContext';

export default function Settings() {
  const { user } = useAuth();
  const [saved, setSaved] = useState(false);

  const handleSave = (e) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="page">
      <div className="page-header">
        <h2>Settings</h2>
        <p>Manage your account preferences</p>
      </div>

      {saved && <div className="alert alert-success" role="status">Settings saved!</div>}

      <div className="settings-grid">
        <section className="card">
          <h3>Profile</h3>
          <form onSubmit={handleSave}>
            <div className="form-group">
              <label htmlFor="settings-username">Username</label>
              <input id="settings-username" type="text" value={user?.username || ''} disabled />
              <small className="form-hint">Username cannot be changed</small>
            </div>
            <div className="form-group">
              <label htmlFor="settings-email">Email</label>
              <input id="settings-email" type="email" placeholder="email@example.com" />
            </div>
            <button type="submit" className="btn btn-primary">Save changes</button>
          </form>
        </section>

        <section className="card">
          <h3>Preferences</h3>
          <div className="form-group">
            <label className="checkbox-label">
              <input type="checkbox" defaultChecked />
              Receive email notifications
            </label>
          </div>
          <div className="form-group">
            <label className="checkbox-label">
              <input type="checkbox" defaultChecked />
              Show recent notes on dashboard
            </label>
          </div>
          <div className="form-group">
            <label htmlFor="settings-theme">Theme</label>
            <select id="settings-theme" defaultValue="light">
              <option value="light">Light</option>
              <option value="dark">Dark</option>
              <option value="system">System</option>
            </select>
          </div>
        </section>

        <section className="card">
          <h3>Account</h3>
          <p className="muted">Manage your session and security.</p>
          <div className="form-group">
            <label htmlFor="settings-password">Current password</label>
            <input id="settings-password" type="password" autoComplete="current-password" />
          </div>
          <div className="form-group">
            <label htmlFor="settings-new-password">New password</label>
            <input id="settings-new-password" type="password" minLength={8} autoComplete="new-password" />
          </div>
          <button type="button" className="btn btn-danger">Danger zone - Delete account</button>
        </section>
      </div>
    </div>
  );
}