/**
 * Analytics and observability tracking
 * Supports both Google Analytics (GA4) and custom analytics
 * Tracks page views, user actions, and key events
 */

interface AnalyticsEvent {
  event: string;
  properties?: Record<string, any>;
  timestamp: string;
  path?: string;
  user_id?: string;
}

// Declare gtag function for TypeScript
declare global {
  interface Window {
    gtag?: (...args: any[]) => void;
    dataLayer?: any[];
  }
}

class Analytics {
  private enabled: boolean = true;
  private endpoint: string = '/api/analytics';
  private events: AnalyticsEvent[] = [];
  private flushInterval: number = 5000; // Flush every 5 seconds
  private flushTimer: NodeJS.Timeout | null = null;
  private gaEnabled: boolean = false;
  private gaMeasurementId: string | null = null;

  constructor() {
    // Check if analytics is disabled via environment or localStorage
    if (typeof window !== 'undefined') {
      const disabled = localStorage.getItem('analytics_disabled') === 'true';
      if (disabled) {
        this.enabled = false;
        return;
      }

      // Check for Google Analytics Measurement ID
      // Priority: 1) Vite env var, 2) Backend config (fetched later), 3) disabled
      this.gaMeasurementId = import.meta.env.VITE_GA_MEASUREMENT_ID || null;
      this.gaEnabled = !!this.gaMeasurementId;

      // Try to get GA ID from backend config if not in env
      if (!this.gaMeasurementId) {
        this.loadGAFromBackend();
      } else if (this.gaEnabled && this.gaMeasurementId) {
        this.initializeGoogleAnalytics();
      }
    }

    // Start periodic flush for custom analytics
    this.startFlushTimer();
    
    // Flush on page unload
    if (typeof window !== 'undefined') {
      window.addEventListener('beforeunload', () => {
        this.flush();
      });
    }
  }

  async loadGAFromBackend() {
    try {
      const response = await fetch('/api/config');
      if (response.ok) {
        const config = await response.json();
        if (config.gaMeasurementId && !this.gaMeasurementId) {
          this.gaMeasurementId = config.gaMeasurementId;
          this.gaEnabled = true;
          this.initializeGoogleAnalytics();
        }
      }
    } catch (error) {
      // Backend config not available, that's okay
      console.debug('Could not load GA config from backend:', error);
    }
  }

  private initializeGoogleAnalytics() {
    if (!this.gaMeasurementId || typeof window === 'undefined') return;

    // Initialize dataLayer
    window.dataLayer = window.dataLayer || [];
    
    // Define gtag function
    function gtag(...args: any[]) {
      window.dataLayer!.push(args);
    }
    window.gtag = gtag;

    // Initialize GA
    gtag('js', new Date());
    gtag('config', this.gaMeasurementId, {
      send_page_view: false, // We'll send page views manually
    });

    // Load GA script
    const script = document.createElement('script');
    script.async = true;
    script.src = `https://www.googletagmanager.com/gtag/js?id=${this.gaMeasurementId}`;
    document.head.appendChild(script);
  }

  private startFlushTimer() {
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
    }
    this.flushTimer = setInterval(() => {
      this.flush();
    }, this.flushInterval);
  }

  /**
   * Track a page view
   */
  trackPageView(path: string, user_id?: string) {
    if (!this.enabled) return;

    const event: AnalyticsEvent = {
      event: 'page_view',
      properties: {
        path,
        referrer: document.referrer || undefined,
        user_agent: navigator.userAgent,
        screen_width: window.screen.width,
        screen_height: window.screen.height,
        viewport_width: window.innerWidth,
        viewport_height: window.innerHeight,
      },
      timestamp: new Date().toISOString(),
      path,
      user_id,
    };

    this.addEvent(event);
  }

  /**
   * Track a custom event
   */
  trackEvent(eventName: string, properties?: Record<string, any>, user_id?: string) {
    if (!this.enabled) return;

    // Send to Google Analytics
    if (this.gaEnabled && window.gtag) {
      window.gtag('event', eventName, {
        ...properties,
        user_id: user_id,
      });
    }

    // Also send to custom analytics
    const event: AnalyticsEvent = {
      event: eventName,
      properties: {
        ...properties,
        path: window.location.pathname,
      },
      timestamp: new Date().toISOString(),
      path: window.location.pathname,
      user_id,
    };

    this.addEvent(event);
  }

  /**
   * Track user signup
   */
  trackSignup(user_id: string, method: 'email' | 'google' = 'email') {
    this.trackEvent('user_signup', { method }, user_id);
  }

  /**
   * Track user login
   */
  trackLogin(user_id: string, method: 'email' | 'google' = 'email') {
    this.trackEvent('user_login', { method }, user_id);
  }

  /**
   * Track PDF upload
   */
  trackPdfUpload(user_id?: string, file_size?: number) {
    this.trackEvent('pdf_upload', { file_size }, user_id);
  }

  /**
   * Track web URL addition
   */
  trackWebUrlAdd(user_id?: string) {
    this.trackEvent('web_url_add', {}, user_id);
  }

  /**
   * Track chat message
   */
  trackChatMessage(user_id?: string, message_length?: number) {
    this.trackEvent('chat_message', { message_length }, user_id);
  }

  /**
   * Track error
   */
  trackError(error: Error, context?: string, user_id?: string) {
    this.trackEvent('error', {
      error_message: error.message,
      error_stack: error.stack,
      context,
    }, user_id);
  }

  private addEvent(event: AnalyticsEvent) {
    this.events.push(event);
    
    // Flush immediately if buffer is getting large
    if (this.events.length >= 10) {
      this.flush();
    }
  }

  /**
   * Send events to backend
   */
  private async flush() {
    if (this.events.length === 0) return;

    const eventsToSend = [...this.events];
    this.events = [];

    try {
      // Try to send to backend endpoint
      const response = await fetch(this.endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ events: eventsToSend }),
      });

      if (!response.ok) {
        // If backend endpoint doesn't exist, just log to console
        console.debug('Analytics events:', eventsToSend);
      }
    } catch (error) {
      // Backend endpoint might not exist - that's okay, just log
      console.debug('Analytics events (backend unavailable):', eventsToSend);
    }
  }

  /**
   * Enable/disable analytics
   */
  setEnabled(enabled: boolean) {
    this.enabled = enabled;
    if (typeof window !== 'undefined') {
      localStorage.setItem('analytics_disabled', (!enabled).toString());
    }
  }

  /**
   * Get analytics status
   */
  isEnabled(): boolean {
    return this.enabled;
  }
}

// Export singleton instance
export const analytics = new Analytics();

