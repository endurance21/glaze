import { useCallback, useState, useRef } from 'react';
import { Upload, FileText, X, Link as LinkIcon, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

interface UploadZoneProps {
  onFileUpload: (file: File) => void;
  onUrlSubmit: (url: string) => void;
  isProcessing?: boolean;
}

export function UploadZone({ onFileUpload, onUrlSubmit, isProcessing }: UploadZoneProps) {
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

    const file = e.dataTransfer.files[0];
    if (file && file.type === 'application/pdf') {
      onFileUpload(file);
    }
  }, [onFileUpload]);

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      onFileUpload(file);
    }
    e.target.value = '';
  }, [onFileUpload]);

  const handleUrlSubmit = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    if (urlInput.trim()) {
      onUrlSubmit(urlInput.trim());
      setUrlInput('');
    }
  }, [urlInput, onUrlSubmit]);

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
          onClick={() => fileInputRef.current?.click()}
          className={cn(
            'upload-zone p-12 cursor-pointer group',
            isDragOver && 'dragover'
          )}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf"
            onChange={handleFileSelect}
            className="hidden"
          />
          
          <div className="flex flex-col items-center gap-4 text-center">
            <div className={cn(
              'w-16 h-16 rounded-2xl bg-accent flex items-center justify-center transition-transform',
              'group-hover:scale-105',
              isDragOver && 'scale-110'
            )}>
              {isProcessing ? (
                <Loader2 className="w-8 h-8 text-primary animate-spin" />
              ) : (
                <Upload className="w-8 h-8 text-primary" />
              )}
            </div>
            
            <div>
              <p className="text-foreground font-medium mb-1">
                {isDragOver ? 'Drop your PDF here' : 'Drop a PDF or click to upload'}
              </p>
              <p className="text-sm text-muted-foreground">
                Your document will be indexed for AI-powered search
              </p>
            </div>
          </div>
        </div>
      ) : (
        <form onSubmit={handleUrlSubmit} className="space-y-4">
          <div className="relative">
            <LinkIcon className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground" />
            <textarea
              placeholder="https://example.com/article&#10;https://another-site.com/page&#10;(One URL per line)"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              className="w-full pl-12 pr-4 py-3 h-32 text-base bg-card border border-border rounded-md resize-none focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent"
              rows={4}
            />
          </div>
          <Button 
            type="submit" 
            className="w-full h-12"
            disabled={!urlInput.trim() || isProcessing}
          >
            {isProcessing ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Adding...
              </>
            ) : (
              <>
                <LinkIcon className="w-4 h-4 mr-2" />
                Add Web URL(s)
              </>
            )}
          </Button>
          <p className="text-xs text-muted-foreground text-center">
            Add one or more URLs (one per line). They will be added to your whitelist and used for search when needed.
          </p>
        </form>
      )}
    </div>
  );
}
