/**
 * API client for communicating with the backend.
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/**
 * Custom error class for API errors.
 */
export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public detail?: string
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

/**
 * Get stored auth tokens from cookies/localStorage.
 */
export function getAuthToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('access_token');
}

/**
 * Store auth tokens.
 */
export function setAuthTokens(tokens: {
  access_token: string;
  refresh_token: string;
  expires_in: number;
}): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem('access_token', tokens.access_token);
  localStorage.setItem('refresh_token', tokens.refresh_token);
  localStorage.setItem('token_expires_at', String(Date.now() + tokens.expires_in * 1000));
}

/**
 * Clear auth tokens (logout).
 */
export function clearAuthTokens(): void {
  if (typeof window === 'undefined') return;
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('token_expires_at');
  localStorage.removeItem('user_info');
}

/**
 * Check if user is authenticated.
 */
export function isAuthenticated(): boolean {
  const token = getAuthToken();
  if (!token) return false;
  
  const expiresAt = localStorage.getItem('token_expires_at');
  if (expiresAt && Date.now() > parseInt(expiresAt)) {
    return false;
  }
  return true;
}

/**
 * Make an authenticated API request.
 */
export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getAuthToken();
  
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...options.headers,
  };
  
  if (token) {
    (headers as Record<string, string>)['Authorization'] = `Bearer ${token}`;
  }
  
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new ApiError(
      errorData.detail || `Request failed with status ${response.status}`,
      response.status,
      errorData.detail
    );
  }
  
  return response.json();
}

/**
 * Get the Google OAuth URL from the backend.
 */
export async function getOAuthUrl(): Promise<string> {
  const response = await fetch(`${API_BASE_URL}/api/auth/oauth-url`);
  if (!response.ok) {
    throw new ApiError('Failed to get OAuth URL', response.status);
  }
  const data = await response.json();
  return data.url;
}

/**
 * Exchange OAuth code for tokens.
 */
export async function exchangeOAuthCode(code: string): Promise<{
  access_token: string;
  refresh_token: string;
  expires_in: number;
  user: {
    user_id: string;
    email: string;
    display_name?: string;
  };
}> {
  const response = await fetch(`${API_BASE_URL}/api/auth/callback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ code }),
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new ApiError(
      errorData.detail || 'OAuth callback failed',
      response.status,
      errorData.detail
    );
  }
  
  return response.json();
}

/**
 * Logout the user.
 */
export async function logout(): Promise<void> {
  const token = getAuthToken();
  if (token) {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST' });
    } catch {
      // Best effort logout
    }
  }
  clearAuthTokens();
}

/**
 * Sync response type.
 */
export interface SyncResponse {
  success: boolean;
  emails_synced: number;
  message: string;
}

/**
 * Sync emails from Gmail.
 */
export async function syncEmails(): Promise<SyncResponse> {
  return apiRequest<SyncResponse>('/api/sync', { method: 'POST' });
}
