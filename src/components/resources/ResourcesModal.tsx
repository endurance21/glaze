import { useEffect, useState, useRef, useCallback } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { FileText, Globe, Loader2, X, Upload, Link as LinkIcon, Plus } from 'lucide-react';
import { apiConfig, uploadPDF, addWebUrl, ProgressUpdate } from '@/lib/api';
import { Input } from '@/components/ui/input';
import { Progress } from '@/components/ui/progress';
import { analytics } from '@/lib/analytics';

interface PDF {
  id: string;
  pdf_name: string;
  pdf_path: string;
  status: string;
  created_at: string;
}

interface WebUrl {
  id: string;
  url: string;
  created_at: string;
}

interface ResourcesModalProps {
  isOpen: boolean;
  onClose: () => void;
  onResourceChange?: () => void; // Callback when resources are added/deleted
}

export function ResourcesModal({ isOpen, onClose, onResourceChange }: ResourcesModalProps) {
  const { user, accessToken } = useAuth();
  const [pdfs, setPdfs] = useState<PDF[]>([]);
  const [webUrls, setWebUrls] = useState<WebUrl[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [deletingPdfId, setDeletingPdfId] = useState<string | null>(null);
  const [deletingUrl, setDeletingUrl] = useState<string | null>(null);
  const [showAddPdf, setShowAddPdf] = useState(false);
  const [showAddUrl, setShowAddUrl] = useState(false);
  const [urlInput, setUrlInput] = useState('');
  const [uploadingPdf, setUploadingPdf] = useState(false);
  const [addingUrl, setAddingUrl] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<ProgressUpdate | null>(null);
  const [uploadingFileName, setUploadingFileName] = useState<string>('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (isOpen && user?.id) {
      loadUserData();
    }
  }, [isOpen, user?.id]);

  const loadUserData = async () => {
    if (!user?.id || !accessToken) return;

    setIsLoading(true);
    try {
      // Load PDFs
      const pdfsResponse = await fetch(apiConfig.endpoints.pdfs(user.id));
      if (pdfsResponse.ok) {
        const pdfsData = await pdfsResponse.json();
        setPdfs(pdfsData.pdfs || []);
      }

      // Load web URLs (needs access_token as query param)
      const urlsResponse = await fetch(
        `${apiConfig.endpoints.webUrls(user.id)}&access_token=${accessToken}`
      );
      if (urlsResponse.ok) {
        const urlsData = await urlsResponse.json();
        const urlList = urlsData.urls || [];
        setWebUrls(urlList.map((url: string, index: number) => ({
          id: `url-${index}`,
          url,
          created_at: new Date().toISOString(),
        })));
      }
    } catch (error) {
      console.error('Error loading user data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeletePdf = async (pdfId: string) => {
    if (!user?.id) return;

    setDeletingPdfId(pdfId);
    try {
      const response = await fetch(
        `${apiConfig.baseUrl}/user/pdfs/${pdfId}?user_id=${user.id}`,
        { method: 'DELETE' }
      );

      if (response.ok) {
        setPdfs(pdfs.filter((pdf) => pdf.id !== pdfId));
        onResourceChange?.();
      } else {
        alert('Failed to delete PDF');
      }
    } catch (error) {
      console.error('Error deleting PDF:', error);
      alert('Error deleting PDF');
    } finally {
      setDeletingPdfId(null);
    }
  };

  const handleDeleteUrl = async (url: string) => {
    if (!user?.id || !accessToken) return;

    setDeletingUrl(url);
    try {
      const response = await fetch(
        `${apiConfig.baseUrl}/user/web-urls?user_id=${user.id}`,
        {
          method: 'DELETE',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url, access_token: accessToken }),
        }
      );

      if (response.ok) {
        setWebUrls(webUrls.filter((item) => item.url !== url));
        onResourceChange?.();
      } else {
        alert('Failed to delete URL');
      }
    } catch (error) {
      console.error('Error deleting URL:', error);
      alert('Error deleting URL');
    } finally {
      setDeletingUrl(null);
    }
  };

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file && user?.id) {
      handlePdfUpload(file);
    }
    if (e.target) {
      e.target.value = '';
    }
  }, [user?.id]);

  const handlePdfUpload = async (file: File) => {
    if (!user?.id) return;

    setUploadingPdf(true);
    setUploadingFileName(file.name);
    setUploadProgress({ stage: 'chunking', progress: 0, message: 'Starting upload...' });
    setShowAddPdf(false);
    
    try {
      await uploadPDF(
        file,
        (update: ProgressUpdate) => {
          setUploadProgress(update);
        },
        user.id
      );
      // Reload PDFs
      await loadUserData();
      onResourceChange?.();
      // Keep progress showing for a moment to show success
      if (uploadProgress && uploadProgress.result) {
        setUploadProgress({ 
          stage: 'ready', 
          progress: 100, 
          message: 'Upload complete!',
          result: uploadProgress.result
        });
      }
    } catch (error) {
      console.error('Error uploading PDF:', error);
      setUploadProgress({ stage: 'error', progress: 0, message: `Error: ${error instanceof Error ? error.message : 'Failed to upload PDF'}` });
      alert('Failed to upload PDF. Please try again.');
    } finally {
      setUploadingPdf(false);
      // Clear progress after a delay
      setTimeout(() => {
        setUploadProgress(null);
        setUploadingFileName('');
      }, 2000);
    }
  };

  const handleUrlAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!urlInput.trim() || !user?.id || !accessToken) return;

    setAddingUrl(true);
    try {
      await addWebUrl(urlInput.trim(), user.id, accessToken);
      setUrlInput('');
      setShowAddUrl(false);
      // Reload URLs
      await loadUserData();
      onResourceChange?.();
      
      // Track web URL addition
      analytics.trackWebUrlAdd(user.id);
    } catch (error) {
      console.error('Error adding URL:', error);
      alert('Failed to add URL. Please try again.');
    } finally {
      setAddingUrl(false);
    }
  };

  if (!user) {
    return null;
  }

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-4xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Your Resources</DialogTitle>
          <DialogDescription>
            Manage your uploaded PDFs and web URLs
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6 mt-4">
          {/* PDFs */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-lg font-semibold flex items-center gap-2">
                <FileText className="h-5 w-5" />
                PDFs ({pdfs.length})
              </h3>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setShowAddPdf(!showAddPdf);
                  setShowAddUrl(false);
                }}
                className="gap-2"
              >
                <Plus className="h-4 w-4" />
                Add PDF
              </Button>
            </div>
            
            {showAddPdf && !uploadingPdf && (
              <div className="mb-4 p-4 border rounded-lg bg-muted/50">
                <div className="flex items-center gap-2 mb-2">
                  <Upload className="h-4 w-4 text-muted-foreground" />
                  <span className="text-sm font-medium">Upload PDF</span>
                </div>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf"
                  onChange={handleFileSelect}
                  className="hidden"
                />
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => fileInputRef.current?.click()}
                  className="w-full"
                >
                  <Upload className="h-4 w-4 mr-2" />
                  Choose PDF File
                </Button>
              </div>
            )}
            
            {/* Upload Progress */}
            {uploadingPdf && uploadProgress && (
              <div className="mb-4 p-4 border rounded-lg bg-muted/50">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Loader2 className="h-4 w-4 animate-spin text-primary" />
                      <span className="text-sm font-medium">{uploadingFileName}</span>
                    </div>
                    <span className="text-xs text-muted-foreground">{uploadProgress.progress}%</span>
                  </div>
                  
                  <Progress value={uploadProgress.progress} className="h-2" />
                  
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span className="capitalize">{uploadProgress.stage}</span>
                    {uploadProgress.message && (
                      <>
                        <span>•</span>
                        <span>{uploadProgress.message}</span>
                      </>
                    )}
                  </div>
                  
                  {uploadProgress.stage === 'error' && (
                    <div className="text-xs text-destructive bg-destructive/10 p-2 rounded">
                      {uploadProgress.message}
                    </div>
                  )}
                  
                  {uploadProgress.stage === 'ready' && uploadProgress.result && (
                    <div className="text-xs text-green-600 bg-green-500/10 p-2 rounded">
                      ✅ Upload complete! {uploadProgress.result.pages} pages, {uploadProgress.result.chunks} chunks indexed.
                    </div>
                  )}
                </div>
              </div>
            )}
            {isLoading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : pdfs.length === 0 ? (
              <p className="text-muted-foreground text-center py-8">No PDFs uploaded yet</p>
            ) : (
              <div className="space-y-2">
                {pdfs.map((pdf) => (
                  <div
                    key={pdf.id}
                    className="flex items-center justify-between p-3 rounded-lg border bg-card"
                  >
                    <div className="flex items-center gap-3 flex-1 min-w-0">
                      <FileText className="h-4 w-4 text-muted-foreground flex-shrink-0" />
                      <div className="flex-1 min-w-0">
                        <p className="font-medium truncate">{pdf.pdf_name}</p>
                        <p className="text-xs text-muted-foreground">
                          {new Date(pdf.created_at).toLocaleDateString()}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <span
                        className={`text-xs px-2 py-1 rounded ${
                          pdf.status === 'uploaded'
                            ? 'bg-green-500/10 text-green-500'
                            : pdf.status === 'processing'
                            ? 'bg-yellow-500/10 text-yellow-500'
                            : 'bg-red-500/10 text-red-500'
                        }`}
                      >
                        {pdf.status}
                      </span>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDeletePdf(pdf.id)}
                        disabled={deletingPdfId === pdf.id}
                        className="h-8 w-8 p-0 text-destructive hover:text-destructive"
                      >
                        {deletingPdfId === pdf.id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <X className="h-4 w-4" />
                        )}
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Web URLs */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-lg font-semibold flex items-center gap-2">
                <Globe className="h-5 w-5" />
                Web URLs ({webUrls.length})
              </h3>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setShowAddUrl(!showAddUrl);
                  setShowAddPdf(false);
                }}
                className="gap-2"
              >
                <Plus className="h-4 w-4" />
                Add URL
              </Button>
            </div>
            
            {showAddUrl && (
              <form onSubmit={handleUrlAdd} className="mb-4 p-4 border rounded-lg bg-muted/50 space-y-3">
                <div className="flex items-center gap-2 mb-2">
                  <LinkIcon className="h-4 w-4 text-muted-foreground" />
                  <span className="text-sm font-medium">Add Web URL</span>
                </div>
                <Input
                  type="url"
                  placeholder="https://example.com"
                  value={urlInput}
                  onChange={(e) => setUrlInput(e.target.value)}
                  className="w-full"
                />
                <div className="flex gap-2">
                  <Button
                    type="submit"
                    size="sm"
                    disabled={!urlInput.trim() || addingUrl}
                    className="flex-1"
                  >
                    {addingUrl ? (
                      <>
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                        Adding...
                      </>
                    ) : (
                      <>
                        <LinkIcon className="h-4 w-4 mr-2" />
                        Add URL
                      </>
                    )}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setShowAddUrl(false);
                      setUrlInput('');
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              </form>
            )}
            {isLoading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : webUrls.length === 0 ? (
              <p className="text-muted-foreground text-center py-8">No web URLs added yet</p>
            ) : (
              <div className="space-y-2">
                {webUrls.map((url) => (
                  <div
                    key={url.id}
                    className="flex items-center justify-between p-3 rounded-lg border bg-card"
                  >
                    <div className="flex items-center gap-3 min-w-0 flex-1">
                      <Globe className="h-4 w-4 text-muted-foreground flex-shrink-0" />
                      <a
                        href={url.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-sm text-primary hover:underline truncate flex-1 min-w-0"
                      >
                        {url.url}
                      </a>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleDeleteUrl(url.url)}
                      disabled={deletingUrl === url.url}
                      className="h-8 w-8 p-0 text-destructive hover:text-destructive flex-shrink-0"
                    >
                      {deletingUrl === url.url ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <X className="h-4 w-4" />
                      )}
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

