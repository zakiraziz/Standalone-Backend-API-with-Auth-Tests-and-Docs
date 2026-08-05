const API_BASE = import.meta.env.VITE_API_URL || '/api';

class ApiError extends Error {
  constructor(status, message, data = null) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

let accessToken = localStorage.getItem('z2_access_token');

export function setToken(token) {
  accessToken = token;
  if (token) localStorage.setItem('z2_access_token', token);
  else localStorage.removeItem('z2_access_token');
}

export function getAccessToken() {
  return accessToken;
}

export function clearToken() {
  setToken(null);
}

async function request(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (!response.ok) {
    let data = null;
    try {
      data = await response.json();
    } catch {
      // ignore parse errors
    }
    const message = data?.detail || data?.message || `Request failed with status ${response.status}`;
    throw new ApiError(response.status, message, data);
  }

  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  get: (path, options) => request(path, options),
  post: (path, body, options) => request(path, { method: 'POST', body: JSON.stringify(body), ...options }),
  put: (path, body, options) => request(path, { method: 'PUT', body: JSON.stringify(body), ...options }),
  delete: (path, options) => request(path, { method: 'DELETE', ...options }),

  // Auth
  login: (username, password) => {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    return fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData,
    }).then(async (res) => {
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new ApiError(res.status, data?.detail || 'Login failed', data);
      }
      return res.json();
    });
  },

  register: (username, email, password) =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, email, password }),
    }),

  // Notes
  listNotes: (skip = 0, limit = 100) => request(`/notes/?skip=${skip}&limit=${limit}`),
  getNote: (id) => request(`/notes/${id}`),
  createNote: (title, content) => request('/notes/', { method: 'POST', body: JSON.stringify({ title, content }) }),
  updateNote: (id, data) => request(`/notes/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteNote: (id) => request(`/notes/${id}`, { method: 'DELETE' }),

  // Health
  health: () => request('/health'),
  ready: () => request('/ready'),
};

export { ApiError };