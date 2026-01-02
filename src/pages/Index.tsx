import { useState, useEffect } from 'react';
import { Header } from '@/components/layout/Header';
import { UploadZone } from '@/components/upload/UploadZone';
import { ProcessingPipeline } from '@/components/upload/ProcessingPipeline';
import { MessageList } from '@/components/chat/MessageList';
import { ChatInput } from '@/components/chat/ChatInput';
import { SourcesPanel } from '@/components/chat/SourcesPanel';
import { AuthModal } from '@/components/auth/AuthModal';
import { UserDashboard } from '@/components/dashboard/UserDashboard';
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
  const [showDashboard, setShowDashboard] = useState(false);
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

  // Show dashboard if authenticated and no messages (only on first load)
  useEffect(() => {
    if (isAuthenticated && messages.length === 0 && documents.length === 0) {
      // Only show dashboard on initial load, not after every auth change
      const hasSeenDashboard = sessionStorage.getItem('has-seen-dashboard');
      if (!hasSeenDashboard) {
        setShowDashboard(true);
        sessionStorage.setItem('has-seen-dashboard', 'true');
      }
    } else if (messages.length > 0 || documents.length > 0) {
      setShowDashboard(false);
    }
  }, [isAuthenticated, messages.length, documents.length]);

  const handleChatStart = (message: string) => {
    if (!isAuthenticated) {
      setShowAuthModal(true);
      return;
    }
    setShowDashboard(false); // Hide dashboard when chatting
    sendMessage(message, user?.id, accessToken || undefined);
  };

  const handleAuthSuccess = async () => {
    setShowAuthModal(false);
    // Small delay to ensure auth state is updated
    await new Promise(resolve => setTimeout(resolve, 100));
    
    // Force refresh of resource counts after sign-in
    // The useEffect will handle loading the counts when user/accessToken updates
    // This is just a trigger to ensure the effect runs
  };

  const handleSelectMessage = (messageId: string) => {
    setSelectedMessageId(messageId);
    setShowSources(true);
  };

  const selectedMessage = messages.find((m) => m.id === selectedMessageId);

  // Show dashboard if authenticated and no chat messages
  if (showDashboard && isAuthenticated) {
    return (
      <div className="min-h-screen bg-background flex flex-col">
        <Header />
        <UserDashboard />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header 
        onOpenResources={() => setShowResourcesModal(true)}
        resourceCounts={resourceCounts}
      />
      
      <main className="flex-1 pt-16 flex">
        <div className="flex-1 flex flex-col">
          {/* Upload Section - shown when no messages */}
          {messages.length === 0 && (
            <div className="flex-1 flex flex-col items-center justify-center p-8">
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
              <MessageList
                messages={messages}
                isStreaming={isStreaming}
                onSelectMessage={handleSelectMessage}
                selectedMessageId={selectedMessageId || undefined}
              />
              <div className="p-4 border-t border-border">
                <div className="max-w-3xl mx-auto">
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
                // Reload counts after modal closes (in case resources were deleted)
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
