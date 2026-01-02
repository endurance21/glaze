import { useEffect, useState } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { apiConfig } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { FileText, Globe, LogOut, Trash2, Loader2, X } from 'lucide-react';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';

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

export function UserDashboard() {
  const { user, accessToken, signOut } = useAuth();
  const [pdfs, setPdfs] = useState<PDF[]>([]);
  const [webUrls, setWebUrls] = useState<WebUrl[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isClearing, setIsClearing] = useState(false);
  const [deletingPdfId, setDeletingPdfId] = useState<string | null>(null);
  const [deletingUrl, setDeletingUrl] = useState<string | null>(null);

  useEffect(() => {
    if (user?.id) {
      loadUserData();
    }
  }, [user?.id]);

  const loadUserData = async () => {
    if (!user?.id) return;

    setIsLoading(true);
    try {
      // Load PDFs
      const pdfsResponse = await fetch(apiConfig.endpoints.pdfs(user.id));
      if (pdfsResponse.ok) {
        const pdfsData = await pdfsResponse.json();
        setPdfs(pdfsData.pdfs || []);
      }

      // Load web URLs
      const urlsResponse = await fetch(apiConfig.endpoints.webUrls(user.id));
      if (urlsResponse.ok) {
        const urlsData = await urlsResponse.json();
        // Backend returns array of strings, convert to objects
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

  const handleClearResources = async () => {
    if (!user?.id) return;

    setIsClearing(true);
    try {
      const response = await fetch(apiConfig.endpoints.clearResources(user.id), {
        method: 'POST',
      });

      if (response.ok) {
        setPdfs([]);
        setWebUrls([]);
        alert('All resources cleared successfully!');
      } else {
        alert('Failed to clear resources');
      }
    } catch (error) {
      console.error('Error clearing resources:', error);
      alert('Error clearing resources');
    } finally {
      setIsClearing(false);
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
    if (!user?.id) return;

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

  if (!user) {
    return null;
  }

  return (
    <div className="min-h-screen bg-background p-8">
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-foreground">
              Welcome, {user.name || user.email}!
            </h1>
            <p className="text-muted-foreground mt-1">Manage your documents and web URLs</p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" onClick={signOut}>
              <LogOut className="mr-2 h-4 w-4" />
              Logout
            </Button>
          </div>
        </div>

        {/* Clear Resources */}
        <Card>
          <CardHeader>
            <CardTitle>Danger Zone</CardTitle>
            <CardDescription>Clear all your uploaded resources</CardDescription>
          </CardHeader>
          <CardContent>
            <AlertDialog>
              <AlertDialogTrigger asChild>
                <Button variant="destructive" disabled={isClearing}>
                  {isClearing ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Clearing...
                    </>
                  ) : (
                    <>
                      <Trash2 className="mr-2 h-4 w-4" />
                      Clear All Resources
                    </>
                  )}
                </Button>
              </AlertDialogTrigger>
              <AlertDialogContent>
                <AlertDialogHeader>
                  <AlertDialogTitle>Are you sure?</AlertDialogTitle>
                  <AlertDialogDescription>
                    This will permanently delete all your PDFs and web URLs. This action cannot be undone.
                  </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                  <AlertDialogCancel>Cancel</AlertDialogCancel>
                  <AlertDialogAction onClick={handleClearResources} className="bg-destructive">
                    Clear All
                  </AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>
          </CardContent>
        </Card>

        {/* PDFs */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5" />
              Your PDFs ({pdfs.length})
            </CardTitle>
            <CardDescription>PDFs you've uploaded</CardDescription>
          </CardHeader>
          <CardContent>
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
                          Status: {pdf.status} • {new Date(pdf.created_at).toLocaleDateString()}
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
          </CardContent>
        </Card>

        {/* Web URLs */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Globe className="h-5 w-5" />
              Your Web URLs ({webUrls.length})
            </CardTitle>
            <CardDescription>Web URLs you've added for search. Add multiple URLs (one per line) from the upload section.</CardDescription>
          </CardHeader>
          <CardContent>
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
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

