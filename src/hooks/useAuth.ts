import { useState, useEffect, useCallback } from 'react';
import { apiConfig } from '@/lib/api';
import { analytics } from '@/lib/analytics';

const STORAGE_KEY = 'rag-auth';

export interface User {
  id: string;
  email: string;
  name: string;
}

export interface AuthState {
  user: User | null;
  accessToken: string | null;
  isAuthenticated: boolean;
}

export function useAuth() {
  const [authState, setAuthState] = useState<AuthState>({
    user: null,
    accessToken: null,
    isAuthenticated: false,
  });

  const verifyToken = async (token: string | null): Promise<boolean> => {
    if (!token) return false;
    try {
      const response = await fetch(`${apiConfig.baseUrl}/auth/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ access_token: token }),
      });
      const data = await response.json();
      return data.valid === true;
    } catch {
      return false;
    }
  };

  const clearAuth = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY);
    setAuthState({
      user: null,
      accessToken: null,
      isAuthenticated: false,
    });
    // Dispatch custom event to notify other components
    window.dispatchEvent(new Event('auth-changed'));
  }, []);

  useEffect(() => {
    // Load from localStorage immediately (optimistic load)
    const loadAuth = () => {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        try {
          const parsed = JSON.parse(stored) as AuthState;
          // Set state immediately for better UX
          setAuthState(parsed);
          // Then verify token in background
          verifyToken(parsed.accessToken).then((valid) => {
            if (!valid || !parsed.user) {
              clearAuth();
            }
          });
        } catch {
          clearAuth();
        }
      } else {
        setAuthState({
          user: null,
          accessToken: null,
          isAuthenticated: false,
        });
      }
    };

    loadAuth();

    // Listen for storage changes (when auth is updated in another component/tab)
    const handleStorageChange = (e: StorageEvent) => {
      if (e.key === STORAGE_KEY) {
        loadAuth();
      }
    };

    // Listen for custom auth events (for same-tab updates)
    const handleAuthChange = () => {
      loadAuth();
    };

    window.addEventListener('storage', handleStorageChange);
    window.addEventListener('auth-changed', handleAuthChange);

    return () => {
      window.removeEventListener('storage', handleStorageChange);
      window.removeEventListener('auth-changed', handleAuthChange);
    };
  }, [clearAuth]);

  const signUp = async (email: string, password: string, name: string) => {
    try {
      const response = await fetch(apiConfig.endpoints.signup, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, name }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Sign up failed');
      }

      const data = await response.json();
      const auth: AuthState = {
        user: data.user,
        accessToken: data.session.access_token,
        isAuthenticated: true,
      };

      // Save to localStorage first
      localStorage.setItem(STORAGE_KEY, JSON.stringify(auth));
      
      // Set state directly - this ensures immediate update
      setAuthState(auth);
      
      // Dispatch custom event to notify other components
      window.dispatchEvent(new Event('auth-changed'));
      
      // Track signup
      analytics.trackSignup(data.user.id, 'email');
      
      // Force a small delay to ensure state propagation, then return
      await new Promise(resolve => setTimeout(resolve, 50));
      
      return auth;
    } catch (error) {
      throw error;
    }
  };

  const signIn = async (email: string, password: string) => {
    try {
      const response = await fetch(apiConfig.endpoints.signin, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Sign in failed');
      }

      const data = await response.json();
      const auth: AuthState = {
        user: data.user,
        accessToken: data.session.access_token,
        isAuthenticated: true,
      };

      // Save to localStorage first
      localStorage.setItem(STORAGE_KEY, JSON.stringify(auth));
      
      // Set state directly - this ensures immediate update
      setAuthState(auth);
      
      // Dispatch custom event to notify other components
      window.dispatchEvent(new Event('auth-changed'));
      
      // Track login
      analytics.trackLogin(data.user.id, 'email');
      
      // Force a small delay to ensure state propagation, then return
      await new Promise(resolve => setTimeout(resolve, 50));
      
      return auth;
    } catch (error) {
      throw error;
    }
  };

  const signInWithGoogle = async () => {
    try {
      const response = await fetch(apiConfig.endpoints.googleAuth);
      const data = await response.json();
      // Redirect to Google OAuth
      window.location.href = data.url;
    } catch (error) {
      throw error;
    }
  };

  const signOut = useCallback(() => {
    clearAuth();
  }, [clearAuth]);

  return {
    ...authState,
    signUp,
    signIn,
    signInWithGoogle,
    signOut,
  };
}

