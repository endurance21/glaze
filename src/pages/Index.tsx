import { useState } from 'react';
import { Header } from '@/components/layout/Header';
import { UploadZone } from '@/components/upload/UploadZone';
import { ProcessingPipeline } from '@/components/upload/ProcessingPipeline';
import { MessageList } from '@/components/chat/MessageList';
import { ChatInput } from '@/components/chat/ChatInput';
import { SourcesPanel } from '@/components/chat/SourcesPanel';
import { UserCaptureModal } from '@/components/chat/UserCaptureModal';
import { useDocuments } from '@/hooks/useDocuments';
import { useChat } from '@/hooks/useChat';
import { useUserCapture } from '@/hooks/useUserCapture';
import { cn } from '@/lib/utils';

const Index = () => {
  const { documents, readyDocuments, addPDF, addUrl, removeDocument } = useDocuments();
  const { messages, isStreaming, currentSources, sendMessage } = useChat();
  const { hasBeenCaptured, captureUser } = useUserCapture();
  
  const [showCaptureModal, setShowCaptureModal] = useState(false);
  const [selectedMessageId, setSelectedMessageId] = useState<string | null>(null);
  const [showSources, setShowSources] = useState(false);

  const hasReadyDocs = readyDocuments.length > 0;

  const handleChatStart = (message: string) => {
    if (!hasBeenCaptured) {
      setShowCaptureModal(true);
      return;
    }
    sendMessage(message);
  };

  const handleUserCapture = (name: string, email: string) => {
    captureUser(name, email);
    setShowCaptureModal(false);
  };

  const handleSelectMessage = (messageId: string) => {
    setSelectedMessageId(messageId);
    setShowSources(true);
  };

  const selectedMessage = messages.find((m) => m.id === selectedMessageId);

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header />
      
      <main className="flex-1 pt-16 flex">
        <div className="flex-1 flex flex-col">
          {/* Upload Section - shown when no ready docs or no messages */}
          {(!hasReadyDocs || messages.length === 0) && (
            <div className="flex-1 flex flex-col items-center justify-center p-8">
              <div className="text-center mb-8 max-w-xl stagger-children">
                <h1 className="text-4xl font-semibold text-foreground mb-4">
                  Personal RAG Assistant
                </h1>
                <p className="text-lg text-muted-foreground">
                  Upload documents or scrape web pages to chat with your knowledge base. 
                  Powered by LangChain, Ollama, and Tavily.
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

              {hasReadyDocs && messages.length === 0 && (
                <div className="mt-8 w-full max-w-2xl">
                  <ChatInput onSend={handleChatStart} disabled={isStreaming} />
                </div>
              )}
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
                  <ChatInput onSend={sendMessage} disabled={isStreaming} />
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

      {/* User Capture Modal */}
      <UserCaptureModal
        isOpen={showCaptureModal}
        onSubmit={handleUserCapture}
        onClose={() => setShowCaptureModal(false)}
      />
    </div>
  );
};

export default Index;
