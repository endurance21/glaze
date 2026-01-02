import { useState, useCallback, useEffect } from 'react';
import { uploadPDF, getProcessingStatus, addWebUrl, getUserPdfs, getUserWebUrls } from '@/lib/api';
import { useAuth } from './useAuth';

// Error boundary helper
const handleError = (error: unknown, context: string) => {
  console.error(`Error in ${context}:`, error);
  // Don't crash the app - just log the error
  return error instanceof Error ? error.message : 'Unknown error';
};

export type ProcessingStage = 'idle' | 'uploading' | 'chunking' | 'embedding' | 'ready' | 'error';

export interface Document {
  id: string;
  name: string;
  type: 'pdf' | 'url';
  stage: ProcessingStage;
  progress: number;
  error?: string;
  message?: string; // Progress message from backend
}

export function useDocuments() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const { user, accessToken } = useAuth();
  const [isLoading, setIsLoading] = useState(false);
  
  // Don't load documents from database - they're only in the modal

  // Error boundary - prevent crashes
  const safeUpdateDocument = useCallback((id: string, updates: Partial<Document>) => {
    try {
      setDocuments((prev) =>
        prev.map((doc) => (doc.id === id ? { ...doc, ...updates } : doc))
      );
    } catch (error) {
      handleError(error, 'updateDocument');
    }
  }, []);

  const updateDocument = safeUpdateDocument;

  const removeDocument = useCallback((id: string) => {
    setDocuments((prev) => prev.filter((doc) => doc.id !== id));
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
    
    // Add document to state for progress tracking
    const newDoc: Document = {
      id: tempId,
      name: file.name,
      type: 'pdf',
      stage: 'uploading',
      progress: 0,
      message: 'Starting upload...'
    };
    setDocuments((prev) => [...prev, newDoc]);
    
    try {
      // Upload with progress tracking
      await uploadPDF(file, (update) => {
        // Update document state with progress
        const stageMap: Record<string, ProcessingStage> = {
          'uploading': 'uploading',
          'chunking': 'chunking',
          'embedding': 'embedding',
          'storing': 'embedding',
          'ready': 'ready',
          'error': 'error'
        };
        
        const stage = stageMap[update.stage] || 'uploading';
        const progress = update.progress || 0;
        const message = update.message || '';
        
        updateDocument(tempId, {
          stage,
          progress,
          message,
          error: stage === 'error' ? message : undefined
        });
      }, user?.id);
      
      // Mark as ready after successful upload
      updateDocument(tempId, {
        stage: 'ready',
        progress: 100,
        message: 'Upload complete'
      });
      
      // Remove from state after a delay (so user can see completion)
      setTimeout(() => {
        removeDocument(tempId);
      }, 3000);
      
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Upload failed';
      handleError(error, 'addPDF');
      
      // Update document to error state
      updateDocument(tempId, {
        stage: 'error',
        progress: 0,
        error: errorMessage
      });
      
      // Remove error document after delay
      setTimeout(() => {
        removeDocument(tempId);
      }, 5000);
    }
  }, [user?.id, updateDocument, removeDocument]);

  const addUrl = useCallback(async (urlInput: string) => {
    try {
      if (!user?.id || !accessToken) {
        throw new Error('Please sign in to add web URLs');
      }

      // Parse multiple URLs (one per line)
      const urlLines = urlInput
        .split('\n')
        .map(line => line.trim())
        .filter(line => line.length > 0);

      if (urlLines.length === 0) {
        throw new Error('Please enter at least one URL');
      }

      // Create document entries for each URL
      const urlDocs: Document[] = urlLines.map((url, index) => {
        const tempId = crypto.randomUUID();
        
        // Extract domain for display name
        let displayName = url;
        try {
          const urlObj = new URL(url.startsWith('http') ? url : `https://${url}`);
          displayName = urlObj.hostname + urlObj.pathname.slice(0, 30);
        } catch {
          // Use raw URL if parsing fails
        }

        return {
          id: tempId,
          name: displayName,
          type: 'url' as const,
          stage: 'uploading' as ProcessingStage,
          progress: 0,
        };
      });

      // Add all URLs to database (don't add to frontend state)
      let successCount = 0;
      let errorCount = 0;
      const errors: string[] = [];

      for (let i = 0; i < urlLines.length; i++) {
        const url = urlLines[i];
        
        try {
          await addWebUrl(url, user.id, accessToken);
          successCount++;
        } catch (error) {
          handleError(error, `addWebUrl for ${url}`);
          errorCount++;
          errors.push(`${url}: ${error instanceof Error ? error.message : 'Failed to add URL'}`);
        }
      }

      // Show summary if multiple URLs
      if (urlLines.length > 1) {
        if (errorCount > 0) {
          throw new Error(`${successCount} added, ${errorCount} failed:\n${errors.join('\n')}`);
        }
      } else if (errorCount > 0) {
        throw new Error(errors[0]);
      }
    } catch (error) {
      handleError(error, 'addUrl');
      throw error; // Re-throw so UI can show error
    }
  }, [updateDocument, user, accessToken]);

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
    isLoading,
  };
}
