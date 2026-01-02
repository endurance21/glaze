import { useState, useCallback } from 'react';
import { uploadPDF, scrapeUrl, getProcessingStatus } from '@/lib/api';

export type ProcessingStage = 'idle' | 'uploading' | 'chunking' | 'embedding' | 'ready' | 'error';

export interface Document {
  id: string;
  name: string;
  type: 'pdf' | 'url';
  stage: ProcessingStage;
  progress: number;
  error?: string;
}

export function useDocuments() {
  const [documents, setDocuments] = useState<Document[]>([]);

  const updateDocument = useCallback((id: string, updates: Partial<Document>) => {
    setDocuments((prev) =>
      prev.map((doc) => (doc.id === id ? { ...doc, ...updates } : doc))
    );
  }, []);

  const pollStatus = useCallback(async (id: string) => {
    const maxAttempts = 60;
    let attempts = 0;

    const poll = async () => {
      if (attempts >= maxAttempts) {
        updateDocument(id, { stage: 'error', error: 'Processing timeout' });
        return;
      }

      try {
        const status = await getProcessingStatus(id);
        updateDocument(id, { stage: status.status, progress: status.progress });

        if (status.status !== 'ready' && status.status !== 'error') {
          attempts++;
          setTimeout(poll, 1000);
        } else if (status.status === 'error') {
          updateDocument(id, { error: status.message });
        }
      } catch (error) {
        console.error('Status poll error:', error);
        updateDocument(id, { stage: 'error', error: 'Failed to check status' });
      }
    };

    poll();
  }, [updateDocument]);

  const addPDF = useCallback(async (file: File) => {
    const tempId = crypto.randomUUID();
    
    const newDoc: Document = {
      id: tempId,
      name: file.name,
      type: 'pdf',
      stage: 'uploading',
      progress: 0,
    };

    setDocuments((prev) => [...prev, newDoc]);

    try {
      const { id } = await uploadPDF(file, (progress) => {
        updateDocument(tempId, { progress });
      });

      updateDocument(tempId, { id, stage: 'chunking', progress: 0 });
      pollStatus(id);
    } catch (error) {
      console.error('Upload error:', error);
      updateDocument(tempId, { 
        stage: 'error', 
        error: error instanceof Error ? error.message : 'Upload failed' 
      });
    }
  }, [updateDocument, pollStatus]);

  const addUrl = useCallback(async (url: string) => {
    const tempId = crypto.randomUUID();
    
    // Extract domain for display name
    let displayName = url;
    try {
      const urlObj = new URL(url);
      displayName = urlObj.hostname + urlObj.pathname.slice(0, 30);
    } catch {
      // Use raw URL if parsing fails
    }

    const newDoc: Document = {
      id: tempId,
      name: displayName,
      type: 'url',
      stage: 'uploading',
      progress: 0,
    };

    setDocuments((prev) => [...prev, newDoc]);

    try {
      const { id } = await scrapeUrl(url);
      updateDocument(tempId, { id, stage: 'chunking', progress: 0 });
      pollStatus(id);
    } catch (error) {
      console.error('Scrape error:', error);
      updateDocument(tempId, { 
        stage: 'error', 
        error: error instanceof Error ? error.message : 'Scrape failed' 
      });
    }
  }, [updateDocument, pollStatus]);

  const removeDocument = useCallback((id: string) => {
    setDocuments((prev) => prev.filter((doc) => doc.id !== id));
  }, []);

  const readyDocuments = documents.filter((doc) => doc.stage === 'ready');
  const processingDocuments = documents.filter(
    (doc) => doc.stage !== 'ready' && doc.stage !== 'error' && doc.stage !== 'idle'
  );

  return {
    documents,
    readyDocuments,
    processingDocuments,
    addPDF,
    addUrl,
    removeDocument,
  };
}
