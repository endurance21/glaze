const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const apiConfig = {
  baseUrl: API_BASE_URL,
  endpoints: {
    upload: `${API_BASE_URL}/upload`,
    scrape: `${API_BASE_URL}/scrape`,
    status: (id: string) => `${API_BASE_URL}/status/${id}`,
    chat: `${API_BASE_URL}/chat`,
    sources: (messageId: string) => `${API_BASE_URL}/sources/${messageId}`,
  },
};

export async function uploadPDF(file: File, onProgress?: (progress: number) => void): Promise<{ id: string }> {
  const formData = new FormData();
  formData.append('file', file);

  const xhr = new XMLHttpRequest();
  
  return new Promise((resolve, reject) => {
    xhr.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable && onProgress) {
        const progress = (event.loaded / event.total) * 100;
        onProgress(progress);
      }
    });

    xhr.addEventListener('load', () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText));
      } else {
        reject(new Error(`Upload failed: ${xhr.statusText}`));
      }
    });

    xhr.addEventListener('error', () => reject(new Error('Upload failed')));
    xhr.open('POST', apiConfig.endpoints.upload);
    xhr.send(formData);
  });
}

export async function scrapeUrl(url: string): Promise<{ id: string }> {
  const response = await fetch(apiConfig.endpoints.scrape, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  });

  if (!response.ok) {
    throw new Error(`Scrape failed: ${response.statusText}`);
  }

  return response.json();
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
  history: ChatMessage[]
): AsyncGenerator<string, void, unknown> {
  const response = await fetch(apiConfig.endpoints.chat, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history }),
  });

  if (!response.ok) {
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
