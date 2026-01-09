// Get API base URL from backend config endpoint
// This allows the backend to control the API URL via environment variables
// Priority: 1) VITE_API_BASE_URL env var, 2) Backend /api/config endpoint, 3) Default

// Default URL (used during build and as fallback)
const getDefaultApiUrl = () => {
  if (import.meta.env.VITE_API_BASE_URL) {
    return import.meta.env.VITE_API_BASE_URL;
  }
  return import.meta.env.PROD 
    ? 'https://gobopersonalassistant-production.up.railway.app' 
    : 'http://localhost:5001';
};

let API_BASE_URL = getDefaultApiUrl();

// Function to initialize API config from backend
let configInitialized = false;
export async function initializeApiConfig(): Promise<void> {
  if (configInitialized || typeof window === 'undefined') {
    return;
  }
  
  try {
    const response = await fetch('/api/config');
    if (response.ok) {
      const config = await response.json();
      if (config.apiBaseUrl !== undefined) {
        // If apiBaseUrl is empty string, use relative URLs (same origin)
        // This fixes mixed content issues when frontend and backend are on same domain
        API_BASE_URL = config.apiBaseUrl || '';
        // Update apiConfig
        apiConfig.baseUrl = API_BASE_URL;
        // Rebuild endpoints with new base URL
        apiConfig.endpoints = {
          upload: `${API_BASE_URL}/upload`,
          scrape: `${API_BASE_URL}/scrape`,
          status: (id: string) => `${API_BASE_URL}/status/${id}`,
          chat: `${API_BASE_URL}/chat`,
          sources: (messageId: string) => `${API_BASE_URL}/sources/${messageId}`,
          signup: `${API_BASE_URL}/auth/signup`,
          signin: `${API_BASE_URL}/auth/signin`,
          googleAuth: `${API_BASE_URL}/auth/google`,
          webUrls: (userId: string) => `${API_BASE_URL}/user/web-urls?user_id=${userId}`,
          pdfs: (userId: string) => `${API_BASE_URL}/user/pdfs?user_id=${userId}`,
          clearResources: (userId: string) => `${API_BASE_URL}/user/clear-resources?user_id=${userId}`,
        };
        configInitialized = true;
      }
    }
  } catch (error) {
    // If config endpoint fails, use default (already set)
    console.warn('Failed to fetch API config from backend, using default:', error);
  }
}

export const apiConfig = {
  baseUrl: API_BASE_URL,
  endpoints: {
    upload: `${API_BASE_URL}/upload`,
    scrape: `${API_BASE_URL}/scrape`,
    status: (id: string) => `${API_BASE_URL}/status/${id}`,
    chat: `${API_BASE_URL}/chat`,
    sources: (messageId: string) => `${API_BASE_URL}/sources/${messageId}`,
    signup: `${API_BASE_URL}/auth/signup`,
    signin: `${API_BASE_URL}/auth/signin`,
    googleAuth: `${API_BASE_URL}/auth/google`,
    webUrls: (userId: string) => `${API_BASE_URL}/user/web-urls?user_id=${userId}`,
    pdfs: (userId: string) => `${API_BASE_URL}/user/pdfs?user_id=${userId}`,
    clearResources: (userId: string) => `${API_BASE_URL}/user/clear-resources?user_id=${userId}`,
  },
};

export interface ProgressUpdate {
  stage: 'chunking' | 'embedding' | 'storing' | 'ready' | 'error';
  progress: number;
  message: string;
  result?: {
    status: string;
    pages: number;
    chunks: number;
    document_ids: string[];
  };
}

export async function uploadPDF(
  file: File,
  onProgress?: (update: ProgressUpdate) => void,
  userId?: string
): Promise<{ status: string; pages: number; chunks: number; document_ids: string[] }> {
  const formData = new FormData();
  formData.append('file', file);
  if (userId) {
    formData.append('user_id', userId);
  }

  // Use fetch with timeout for large files
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 600000); // 10 minute timeout

  try {
    // Upload file and get SSE stream
    const response = await fetch(apiConfig.endpoints.upload, {
      method: 'POST',
      body: formData,
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      throw new Error(`Upload failed: ${response.statusText}`);
    }

    // Read the SSE stream
    const reader = response.body?.getReader();
    if (!reader) {
      throw new Error('No response body');
    }

    const decoder = new TextDecoder();
    let finalResult: any = null;
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || ''; // Keep incomplete line in buffer

      for (const line of lines) {
        if (line.trim() && line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6)) as ProgressUpdate;
            
            if (onProgress) {
              onProgress(data);
            }

            if (data.stage === 'ready' && data.result) {
              finalResult = data.result;
            } else if (data.stage === 'error') {
              throw new Error(data.message);
            }
          } catch (e) {
            console.error('Error parsing progress update:', e, line);
          }
        }
      }
    }

    // Process remaining buffer
    if (buffer.trim() && buffer.startsWith('data: ')) {
      try {
        const data = JSON.parse(buffer.slice(6)) as ProgressUpdate;
        if (onProgress) onProgress(data);
        if (data.stage === 'ready' && data.result) {
          finalResult = data.result;
        }
      } catch (e) {
        console.error('Error parsing final update:', e);
      }
    }

    if (!finalResult) {
      throw new Error('Processing did not complete');
    }

    return finalResult;
  } catch (error) {
    clearTimeout(timeoutId);
    if (error instanceof Error && error.name === 'AbortError') {
      throw new Error('Upload timeout - file is too large or processing is taking too long');
    }
    throw error;
  }
}

export async function addWebUrl(url: string, userId: string, accessToken: string): Promise<void> {
  const response = await fetch(apiConfig.endpoints.webUrls(userId), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, access_token: accessToken }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(error.detail || 'Failed to add URL');
  }
}

export async function getProcessingStatus(id: string): Promise<{
  status: 'uploading' | 'chunking' | 'embedding' | 'ready' | 'error';
  progress: number;
  message?: string;
}> {
  const response = await fetch(apiConfig.endpoints.status(id));
  
  if (!response.ok) {
    throw new Error(`Status check failed: ${response.statusText}`);
  }

  return response.json();
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  id: string;
  sources?: Source[];
}

export interface Source {
  id: string;
  content: string;
  document: string;
  page?: number;
  score: number;
}

export async function* streamChat(
  message: string,
  history: ChatMessage[],
  userId?: string,
  accessToken?: string
): AsyncGenerator<string, void, unknown> {
  const response = await fetch(apiConfig.endpoints.chat, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      message, 
      history: history.map((m) => ({ role: m.role, content: m.content })),
      user_id: userId,
      access_token: accessToken,
    }),
  });

  if (!response.ok) {
    // Check if it's an auth error
    if (response.status === 401) {
      const text = await response.text();
      try {
        const data = JSON.parse(text);
        if (data.error === 'auth_required') {
          throw new Error('AUTH_REQUIRED');
        }
      } catch {
        // Not JSON, continue with normal error
      }
    }
    throw new Error(`Chat failed: ${response.statusText}`);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error('No response body');
  }

  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const chunk = decoder.decode(value, { stream: true });
    yield chunk;
  }
}

export async function getSources(messageId: string): Promise<Source[]> {
  const response = await fetch(apiConfig.endpoints.sources(messageId));
  
  if (!response.ok) {
    throw new Error(`Failed to get sources: ${response.statusText}`);
  }

  return response.json();
}

export async function getUserPdfs(userId: string): Promise<any[]> {
  const response = await fetch(apiConfig.endpoints.pdfs(userId));
  
  if (!response.ok) {
    throw new Error(`Failed to get PDFs: ${response.statusText}`);
  }

  const data = await response.json();
  return data.pdfs || [];
}

export async function getUserWebUrls(userId: string, accessToken: string): Promise<string[]> {
  // Backend expects access_token as query parameter
  const url = `${apiConfig.endpoints.webUrls(userId)}&access_token=${accessToken}`;
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
  });
  
  if (!response.ok) {
    throw new Error(`Failed to get web URLs: ${response.statusText}`);
  }

  const data = await response.json();
  return data.urls || [];
}
