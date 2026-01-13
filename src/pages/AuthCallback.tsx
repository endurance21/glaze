import { useEffect, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { analytics } from '@/lib/analytics';

const AuthCallback = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const handleCallback = async () => {
      try {
        // Extract tokens from URL hash (Supabase sends them in the hash fragment)
        const hash = location.hash.substring(1); // Remove the '#' character
        const params = new URLSearchParams(hash);
        
        const accessToken = params.get('access_token');
        const refreshToken = params.get('refresh_token');
        const errorParam = params.get('error');
        const errorDescription = params.get('error_description');

        // Check for errors
        if (errorParam) {
          setError(errorDescription || errorParam);
          setTimeout(() => navigate('/app'), 3000);
          return;
        }

        if (!accessToken) {
          setError('No access token received');
          setTimeout(() => navigate('/app'), 3000);
          return;
        }

        // Call backend to process OAuth callback (decode token, create/update user)
        const { apiConfig } = await import('@/lib/api');
        const response = await fetch(`${apiConfig.baseUrl}/auth/oauth-callback`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            access_token: accessToken,
            refresh_token: refreshToken 
          }),
        });

        if (!response.ok) {
          const errorData = await response.json().catch(() => ({ detail: 'Authentication failed' }));
          setError(errorData.detail || 'Failed to process authentication');
          setTimeout(() => navigate('/app'), 3000);
          return;
        }

        const data = await response.json();
        
        if (data.user && data.session) {
          // Create session (same format as email auth)
          const sessionData = {
            user: data.user,
            accessToken: data.session.access_token, // This is the user_id from backend
            isAuthenticated: true
          };

          // Save to localStorage
          localStorage.setItem('rag-auth', JSON.stringify(sessionData));
          window.dispatchEvent(new Event('auth-changed'));

          // Track login
          analytics.trackLogin(data.user.id, 'google');

          // Redirect to app
          navigate('/app');
        } else {
          setError('Invalid response from server');
          setTimeout(() => navigate('/app'), 3000);
        }
      } catch (err) {
        console.error('OAuth callback error:', err);
        setError(err instanceof Error ? err.message : 'Authentication failed');
        setTimeout(() => navigate('/app'), 3000);
      }
    };

    handleCallback();
  }, [location, navigate]);

  return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="text-center">
        {error ? (
          <>
            <div className="text-destructive mb-4">
              <p className="text-lg font-semibold">Authentication Error</p>
              <p className="text-sm">{error}</p>
            </div>
            <p className="text-muted-foreground text-sm">Redirecting to app...</p>
          </>
        ) : (
          <>
            <Loader2 className="w-8 h-8 text-primary animate-spin mx-auto mb-4" />
            <p className="text-muted-foreground">Completing sign in...</p>
          </>
        )}
      </div>
    </div>
  );
};

export default AuthCallback;

