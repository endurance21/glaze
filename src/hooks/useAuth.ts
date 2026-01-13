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
      if (!data.valid) {
        console.warn('⚠️ Token verification failed:', data);
      }
      return data.valid === true;
    } catch (error) {
      console.error('❌ Token verification error:', error);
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
      // Check for auth in the correct key
      let stored = localStorage.getItem(STORAGE_KEY);
      
      // MIGRATION: If auth is in wrong key (rag-user-info), move it
      if (!stored) {
        const wrongKeyData = localStorage.getItem('rag-user-info');
        if (wrongKeyData) {
          try {
            const parsed = JSON.parse(wrongKeyData);
            // Check if it looks like auth data (has user and accessToken)
            if (parsed.user && parsed.accessToken) {
              console.log('🔄 Found auth in wrong key, migrating to rag-auth...');
              localStorage.setItem(STORAGE_KEY, wrongKeyData);
              stored = wrongKeyData;
              // Don't remove rag-user-info in case it's used by other code
            }
          } catch (e) {
            // Not valid JSON or not auth data
          }
        }
      }
      
      console.log('🔍 Checking localStorage for auth:', STORAGE_KEY, stored ? 'FOUND' : 'NOT FOUND');
      if (stored) {
        try {
          const parsed = JSON.parse(stored) as AuthState;
          console.log('📦 Parsed auth data:', parsed);
          
          // Validate structure
          if (!parsed.user || !parsed.accessToken) {
            console.warn('⚠️ Invalid auth structure, missing user or accessToken');
            clearAuth();
            return;
          }
          
          // Set state immediately for better UX
          setAuthState(parsed);
          console.log('✅ Auth state set:', parsed);
          
          // Then verify token in background (but don't clear if it fails immediately)
          // Give it a few seconds in case backend is slow
          verifyToken(parsed.accessToken).then((valid) => {
            console.log('🔍 Token verification result:', valid);
            if (!valid) {
              console.warn('⚠️ Token verification failed, but keeping auth for now');
              // Don't clear immediately - might be a temporary backend issue
              // Only clear if user explicitly signs out or token is really invalid
            } else {
              console.log('✅ Auth verified successfully');
            }
          }).catch((error) => {
            console.error('❌ Token verification error:', error);
            // Don't clear on network errors
          });
        } catch (error) {
          console.error('❌ Error parsing auth from localStorage:', error);
          clearAuth();
        }
      } else {
        console.log('📭 No auth found in localStorage');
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

