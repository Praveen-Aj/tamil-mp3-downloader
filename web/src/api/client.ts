/**
 * Universal Typed HTTP Client for FastAPI Backend.
 */

import { ApiResponse } from './types';

/**
 * Keep the frontend deployable as a static Cloudflare Pages site.
 *
 * Local development uses the Vite proxy when VITE_API_URL is omitted. In a
 * hosted deployment, set it to the public FastAPI origin, for example:
 * https://api.example.com/api
 */
export const API_BASE_URL = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '');
const API_KEY = import.meta.env.VITE_API_KEY || '';

const addApiKey = (url: string) => {
  if (!API_KEY) return url;
  const separator = url.includes('?') ? '&' : '?';
  return `${url}${separator}api_key=${encodeURIComponent(API_KEY)}`;
};

export function getWebSocketUrl(path = '/downloads/ws'): string {
  const apiUrl = new URL(API_BASE_URL, window.location.origin);
  apiUrl.protocol = apiUrl.protocol === 'https:' ? 'wss:' : 'ws:';
  apiUrl.pathname = `${apiUrl.pathname.replace(/\/$/, '')}${path.startsWith('/') ? path : `/${path}`}`;
  return addApiKey(apiUrl.toString());
}

export class ApiError extends Error {
  public status: number;
  public data?: any;

  constructor(message: string, status: number, data?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  const url = `${API_BASE_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
  
  const headers = new Headers(options.headers || {});
  if (!headers.has('Content-Type') && options.body && typeof options.body === 'string') {
    headers.set('Content-Type', 'application/json');
  }
  if (API_KEY) headers.set('X-API-Key', API_KEY);

  try {
    const response = await fetch(url, {
      ...options,
      headers,
    });

    const isJson = response.headers.get('content-type')?.includes('application/json');
    const data = isJson ? await response.json() : null;

    if (!response.ok) {
      const errorMsg = data?.detail || data?.message || `Request failed with status ${response.status}`;
      const guidance = response.status === 401
        ? ' Check the API connection configuration.'
        : response.status >= 500
          ? ' Try again, and check backend status if it continues.'
          : '';
      throw new ApiError(`${errorMsg}${guidance}`, response.status, data);
    }

    return data as ApiResponse<T>;
  } catch (err: any) {
    if (err instanceof ApiError) {
      throw err;
    }
    throw new ApiError('Could not reach the backend. Check that it is running, then try again.', 0);
  }
}

export const api = {
  get: <T>(endpoint: string, params?: Record<string, any>) => {
    let query = '';
    if (params) {
      const cleanParams: Record<string, string> = {};
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null && v !== '') {
          cleanParams[k] = String(v);
        }
      });
      const qs = new URLSearchParams(cleanParams).toString();
      if (qs) query = `?${qs}`;
    }
    return request<T>(`${endpoint}${query}`, { method: 'GET' });
  },

  post: <T>(endpoint: string, body?: any) => {
    return request<T>(endpoint, {
      method: 'POST',
      body: body ? JSON.stringify(body) : undefined,
    });
  },

  put: <T>(endpoint: string, body?: any) => {
    return request<T>(endpoint, {
      method: 'PUT',
      body: body ? JSON.stringify(body) : undefined,
    });
  },

  delete: <T>(endpoint: string, params?: Record<string, any>) => {
    let query = '';
    if (params) {
      const qs = new URLSearchParams(params).toString();
      if (qs) query = `?${qs}`;
    }
    return request<T>(`${endpoint}${query}`, { method: 'DELETE' });
  },

  getArtworkUrl: (category: string, id: string | number, width = 300, height = 300) => {
    return addApiKey(`${API_BASE_URL}/artwork/${category}/${id}?width=${width}&height=${height}`);
  },

  getStreamUrl: (songId: number) => {
    return addApiKey(`${API_BASE_URL}/songs/${songId}/stream`);
  },
};
