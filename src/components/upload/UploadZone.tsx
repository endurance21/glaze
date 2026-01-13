import { useCallback, useState, useRef } from 'react';
import { Upload, FileText, Link as LinkIcon } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';

interface UploadZoneProps {
  onFileUpload: (file: File) => void;
  onUrlSubmit: (url: string) => void;
  isProcessing?: boolean;
  isAuthenticated?: boolean;
  onAuthRequired?: () => void;
}

export function UploadZone({ onFileUpload, onUrlSubmit, isProcessing, isAuthenticated, onAuthRequired }: UploadZoneProps) {
  const [isDragOver, setIsDragOver] = useState(false);
  const [urlInput, setUrlInput] = useState('');
  const [activeTab, setActiveTab] = useState<'pdf' | 'url'>('pdf');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);

    if (!isAuthenticated) {
      onAuthRequired?.();
      return;
    }

    const file = e.dataTransfer.files[0];
    if (file && file.type === 'application/pdf') {
      onFileUpload(file);
    }
  }, [onFileUpload, isAuthenticated, onAuthRequired]);

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    if (!isAuthenticated) {
      onAuthRequired?.();
      e.target.value = '';
      return;
    }

    const file = e.target.files?.[0];
    if (file) {
      onFileUpload(file);
    }
    e.target.value = '';
  }, [onFileUpload, isAuthenticated, onAuthRequired]);

  const handleUrlSubmit = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    
    if (!isAuthenticated) {
      onAuthRequired?.();
      return;
    }

    if (urlInput.trim()) {
      onUrlSubmit(urlInput.trim());
      setUrlInput('');
    }
  }, [urlInput, onUrlSubmit, isAuthenticated, onAuthRequired]);

  const handleClick = useCallback(() => {
    if (!isAuthenticated) {
      onAuthRequired?.();
      return;
    }
    fileInputRef.current?.click();
  }, [isAuthenticated, onAuthRequired]);

  return (
    <div className="w-full max-w-2xl mx-auto">
      {/* Tab Switcher */}
      <div className="flex gap-2 mb-4">
        <button
          onClick={() => setActiveTab('pdf')}
          className={cn(
            'flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all',
            activeTab === 'pdf'
              ? 'bg-primary text-primary-foreground'
              : 'bg-secondary text-secondary-foreground hover:bg-secondary/80'
          )}
        >
          <FileText className="w-4 h-4" />
          PDF Upload
        </button>
        <button
          onClick={() => setActiveTab('url')}
          className={cn(
            'flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all',
            activeTab === 'url'
              ? 'bg-primary text-primary-foreground'
              : 'bg-secondary text-secondary-foreground hover:bg-secondary/80'
          )}
        >
          <LinkIcon className="w-4 h-4" />
          Web URL
        </button>
      </div>

      {activeTab === 'pdf' ? (
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={handleClick}
          className={cn(
            'upload-zone p-8 cursor-pointer group border-2 border-dashed rounded-xl transition-all',
            isDragOver 
              ? 'border-primary bg-primary/5' 
              : 'border-border hover:border-primary/50 hover:bg-accent/50',
            !isAuthenticated && 'opacity-75'
          )}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf"
            onChange={handleFileSelect}
            className="hidden"
          />
          
          <div className="flex flex-col items-center gap-3 text-center">
            <div className={cn(
              'w-12 h-12 rounded-lg bg-accent flex items-center justify-center transition-transform',
              'group-hover:scale-105',
              isDragOver && 'scale-110'
            )}>
              <Upload className="w-6 h-6 text-primary" />
            </div>
            
            <div>
              <p className="text-foreground font-medium text-sm mb-1">
                {isDragOver ? 'Drop your PDF here' : 'Drop a PDF or click to upload'}
              </p>
              {!isAuthenticated && (
                <p className="text-xs text-muted-foreground mt-1">
                  Sign in to upload documents
                </p>
              )}
            </div>
          </div>
        </div>
      ) : (
        <form onSubmit={handleUrlSubmit} className="space-y-3">
          <div className="relative">
            <LinkIcon className="absolute left-3 top-3 w-4 h-4 text-muted-foreground" />
            <textarea
              placeholder="https://example.com/article&#10;https://another-site.com/page"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              disabled={!isAuthenticated}
              className={cn(
                "w-full pl-10 pr-3 py-2.5 h-24 text-sm bg-card border border-border rounded-lg resize-none",
                "focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent",
                !isAuthenticated && "opacity-60 cursor-not-allowed"
              )}
              rows={3}
            />
          </div>
          <Button 
            type="submit" 
            className="w-full"
            disabled={!urlInput.trim() || isProcessing || !isAuthenticated}
          >
            <LinkIcon className="w-4 h-4 mr-2" />
            Add URL{urlInput.includes('\n') ? 's' : ''}
          </Button>
          {!isAuthenticated && (
            <p className="text-xs text-muted-foreground text-center">
              Sign in to add web URLs
            </p>
          )}
        </form>
      )}
    </div>
  );
}
