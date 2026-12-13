/**
 * Global App Context: Navigation, Views, System Health, and Toast Notifications.
 */

import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { systemApi } from '../api/endpoints';
import { SystemStats } from '../api/types';

export type ViewType =
  | 'dashboard'
  | 'songs'
  | 'movies'
  | 'artists'
  | 'charts'
  | 'playlists'
  | 'favorites'
  | 'downloads'
  | 'imports'
  | 'settings'
  | 'search'
  | 'movie_detail'
  | 'artist_detail';

const viewFromPath = (pathname: string): { view: ViewType; entityId: string | null } => {
  const parts = pathname.replace(/^\/+|\/+$/g, '').split('/').filter(Boolean);
  const [section, id] = parts;
  const routes: Record<string, ViewType> = {
    songs: 'songs', movies: 'movies', artists: 'artists', charts: 'charts',
    playlists: 'playlists', favorites: 'favorites', downloads: 'downloads',
    imports: 'imports', settings: 'settings', search: 'search',
  };
  if (!section) return { view: 'dashboard', entityId: null };
  if (section === 'movies' && id) return { view: 'movie_detail', entityId: id };
  if (section === 'artists' && id) return { view: 'artist_detail', entityId: id };
  return { view: routes[section] || 'dashboard', entityId: null };
};

const pathForView = (view: ViewType, entityId: number | string | null) => {
  if (view === 'dashboard') return '/';
  if (view === 'movie_detail') return `/movies/${entityId}`;
  if (view === 'artist_detail') return `/artists/${entityId}`;
  return `/${view}`;
};

export interface ToastMessage {
  id: string;
  type: 'success' | 'error' | 'info' | 'warning';
  title?: string;
  message: string;
}

interface AppContextValue {
  currentView: ViewType;
  selectedEntityId: number | string | null;
  navigateTo: (view: ViewType, entityId?: number | string | null, query?: string) => void;
  stats: SystemStats | null;
  refreshStats: () => Promise<void>;
  toasts: ToastMessage[];
  showToast: (message: string, type?: ToastMessage['type'], title?: string) => void;
  removeToast: (id: string) => void;
  globalSearchQuery: string;
  setGlobalSearchQuery: (q: string) => void;
  isBackendHealthy: boolean;
}

const AppContext = createContext<AppContextValue | null>(null);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const initialRoute = viewFromPath(window.location.pathname);
  const [currentView, setCurrentView] = useState<ViewType>(initialRoute.view);
  const [selectedEntityId, setSelectedEntityId] = useState<number | string | null>(initialRoute.entityId);
  const [stats, setStats] = useState<SystemStats | null>(null);
  const [isBackendHealthy, setIsBackendHealthy] = useState(true);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [globalSearchQuery, setGlobalSearchQuery] = useState(() => new URLSearchParams(window.location.search).get('q') || '');

  const navigateTo = useCallback((view: ViewType, entityId: number | string | null = null, query?: string) => {
    setCurrentView(view);
    setSelectedEntityId(entityId);
    const searchValue = query ?? globalSearchQuery;
    const params = view === 'search' && searchValue.trim() ? `?q=${encodeURIComponent(searchValue.trim())}` : '';
    window.history.pushState({}, '', `${pathForView(view, entityId)}${params}`);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, [globalSearchQuery]);

  useEffect(() => {
    const handlePopState = () => {
      const route = viewFromPath(window.location.pathname);
      setCurrentView(route.view);
      setSelectedEntityId(route.entityId);
      setGlobalSearchQuery(new URLSearchParams(window.location.search).get('q') || '');
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  const showToast = useCallback((message: string, type: ToastMessage['type'] = 'info', title?: string) => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, type, title, message }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const refreshStats = useCallback(async () => {
    try {
      const res = await systemApi.getStats();
      if (res.success && res.data) {
        setStats(res.data);
        setIsBackendHealthy(true);
      }
    } catch (err) {
      setIsBackendHealthy(false);
    }
  }, []);

  useEffect(() => {
    refreshStats();
    const interval = setInterval(refreshStats, 8000);
    return () => clearInterval(interval);
  }, [refreshStats]);

  return (
    <AppContext.Provider
      value={{
        currentView,
        selectedEntityId,
        navigateTo,
        stats,
        refreshStats,
        toasts,
        showToast,
        removeToast,
        globalSearchQuery,
        setGlobalSearchQuery,
        isBackendHealthy,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};
