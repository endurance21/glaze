import { useState, useEffect } from 'react';
import { Header } from '@/components/layout/Header';
import { UploadZone } from '@/components/upload/UploadZone';
import { ProcessingPipeline } from '@/components/upload/ProcessingPipeline';
import { MessageList } from '@/components/chat/MessageList';
import { ChatInput } from '@/components/chat/ChatInput';
import { SourcesPanel } from '@/components/chat/SourcesPanel';
import { AuthModal } from '@/components/auth/AuthModal';
import { ResourcesModal } from '@/components/resources/ResourcesModal';
import { useDocuments } from '@/hooks/useDocuments';
import { useChat } from '@/hooks/useChat';
import { useAuth } from '@/hooks/useAuth';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import { FileText, Globe, BookOpen } from 'lucide-react';

const Index = () => {
  const { documents, readyDocuments, addPDF, addUrl, removeDocument } = useDocuments();
  const { messages, isStreaming, currentSources, sendMessage } = useChat();
  const { isAuthenticated, user, accessToken } = useAuth();
  
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [selectedMessageId, setSelectedMessageId] = useState<string | null>(null);
  const [showSources, setShowSources] = useState(false);
  const [showResourcesModal, setShowResourcesModal] = useState(false);
  const [resourceCounts, setResourceCounts] = useState({ pdfs: 0, urls: 0 });

  const hasReadyDocs = readyDocuments.length > 0;

  // Load resource counts when authenticated
  useEffect(() => {
    const loadResourceCounts = async () => {
      if (!isAuthenticated || !user?.id || !accessToken) {
        setResourceCounts({ pdfs: 0, urls: 0 });
        return;
      }

      // Small delay to ensure auth state is fully propagated
      await new Promise(resolve => setTimeout(resolve, 50));

      try {
        const { getUserPdfs, getUserWebUrls } = await import('@/lib/api');
        const pdfs = await getUserPdfs(user.id);
        const urls = await getUserWebUrls(user.id, accessToken);
        setResourceCounts({ pdfs: pdfs.length, urls: urls.length });
      } catch (error) {
        console.error('Error loading resource counts:', error);
      }
    };

    loadResourceCounts();
  }, [isAuthenticated, user?.id, accessToken]);

  // Don't show dashboard - use ResourcesModal instead
  // Removed dashboard showing logic

  const handleChatStart = (message: string) => {
    if (!isAuthenticated) {
      setShowAuthModal(true);
      return;
    }
    sendMessage(message, user?.id, accessToken || undefined);
  };

  const handleAuthSuccess = async () => {
    setShowAuthModal(false);
    // Force a re-render by triggering state update
    // The useAuth hook should have already updated, but we'll wait a bit for propagation
    await new Promise(resolve => setTimeout(resolve, 200));
    
    // Reload resource counts after auth
    if (isAuthenticated && user?.id && accessToken) {
      try {
        const { getUserPdfs, getUserWebUrls } = await import('@/lib/api');
        const pdfs = await getUserPdfs(user.id);
        const urls = await getUserWebUrls(user.id, accessToken);
        setResourceCounts({ pdfs: pdfs.length, urls: urls.length });
      } catch (error) {
        console.error('Error loading resource counts:', error);
      }
    }
  };

  const handleSelectMessage = (messageId: string) => {
    setSelectedMessageId(messageId);
    setShowSources(true);
  };

  const selectedMessage = messages.find((m) => m.id === selectedMessageId);

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header 
        onOpenResources={() => setShowResourcesModal(true)}
        resourceCounts={resourceCounts}
      />
      
      <main className="flex-1 pt-16 flex overflow-hidden">
        <div className="flex-1 flex flex-col min-h-0">
          {/* Upload Section - shown when no messages */}
          {messages.length === 0 && (
            <div className="flex-1 flex flex-col items-center justify-center p-8 overflow-y-auto">
              <div className="text-center mb-8 max-w-xl stagger-children">
                <h1 className="text-4xl font-semibold text-foreground mb-4">
                  Privacy First AI Chat, Your Data
                </h1>
                <p className="text-lg text-muted-foreground mb-2">
                  Upload documents or add web URLs to chat with your knowledge base.
                </p>
                <p className="text-sm text-muted-foreground/80">
                  We don't use your data to train any models. Completely private.
                </p>
              </div>

              <UploadZone
                onFileUpload={addPDF}
                onUrlSubmit={addUrl}
                isProcessing={documents.some((d) => d.stage !== 'ready' && d.stage !== 'error' && d.stage !== 'idle')}
              />

              {documents.length > 0 && (
                <div className="mt-8 w-full">
                  <ProcessingPipeline documents={documents} onRemove={removeDocument} />
                </div>
              )}

              {/* Always show chat input - works with or without documents */}
              <div className="mt-8 w-full max-w-2xl">
                <ChatInput 
                  onSend={handleChatStart} 
                  disabled={isStreaming}
                  placeholder={hasReadyDocs 
                    ? "Ask about your documents..." 
                    : "Ask me anything (I'll search the web if needed)..."}
                />
                {!hasReadyDocs && (
                  <p className="text-xs text-muted-foreground text-center mt-2">
                    💡 No documents uploaded yet. I'll answer using web search, or you can upload documents for more accurate answers.
                  </p>
                )}
              </div>
            </div>
          )}

          {/* Chat Section - shown when there are messages */}
          {messages.length > 0 && (
            <>
              {/* Messages container - ONLY this div scrolls */}
              <div className="flex-1 min-h-0 overflow-y-auto">
                <MessageList
                  messages={messages}
                  isStreaming={isStreaming}
                  onSelectMessage={handleSelectMessage}
                  selectedMessageId={selectedMessageId || undefined}
                />
              </div>
              {/* Input footer - FIXED at bottom, never scrolls */}
              <div className="flex-shrink-0 p-4 border-t border-border bg-background">
                <div className="max-w-3xl mx-auto space-y-3">
                  {/* Resources Button */}
                  {isAuthenticated && (
                    <div className="flex items-center justify-center">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setShowResourcesModal(true)}
                        className="gap-2"
                      >
                        <FileText className="h-4 w-4" />
                        <Globe className="h-4 w-4" />
                        My Resources
                        {(resourceCounts.pdfs > 0 || resourceCounts.urls > 0) && (
                          <span className="ml-1 px-1.5 py-0.5 text-xs bg-primary text-primary-foreground rounded-full">
                            {resourceCounts.pdfs + resourceCounts.urls}
                          </span>
                        )}
                      </Button>
                    </div>
                  )}
                  <ChatInput 
                    onSend={(message) => sendMessage(message, user?.id, accessToken || undefined)} 
                    disabled={isStreaming} 
                  />
                </div>
              </div>
            </>
          )}
        </div>

        {/* Sources Panel */}
        <SourcesPanel
          sources={selectedMessage?.sources || currentSources}
          isOpen={showSources}
          onClose={() => setShowSources(false)}
        />
      </main>

            {/* Auth Modal */}
            <AuthModal
              isOpen={showAuthModal}
              onClose={() => setShowAuthModal(false)}
              onSuccess={handleAuthSuccess}
            />
            
            {/* Resources Modal */}
            <ResourcesModal 
              isOpen={showResourcesModal} 
              onClose={() => {
                setShowResourcesModal(false);
              }}
              onResourceChange={() => {
                // Reload counts when resources change
                if (isAuthenticated && user?.id && accessToken) {
                  import('@/lib/api').then(({ getUserPdfs, getUserWebUrls }) => {
                    getUserPdfs(user.id).then(pdfs => {
                      getUserWebUrls(user.id, accessToken).then(urls => {
                        setResourceCounts({ pdfs: pdfs.length, urls: urls.length });
                      });
                    });
                  });
                }
              }} 
            />
    </div>
  );
};

export default Index;
