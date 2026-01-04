import { useState, useCallback } from 'react';
import { ChatMessage, streamChat, getSources, Source } from '@/lib/api';
import { analytics } from '@/lib/analytics';

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentSources, setCurrentSources] = useState<Source[]>([]);

  const sendMessage = useCallback(async (content: string, userId?: string, accessToken?: string) => {
    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content,
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsStreaming(true);
    
    // Track chat message
    analytics.trackChatMessage(userId, content.length);

    const assistantMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'assistant',
      content: '',
    };

    setMessages((prev) => [...prev, assistantMessage]);

    try {
      let fullContent = '';
      
      for await (const chunk of streamChat(content, messages, userId, accessToken)) {
        fullContent += chunk;
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessage.id
              ? { ...msg, content: fullContent }
              : msg
          )
        );
      }

      // Fetch sources after streaming completes
      try {
        const sources = await getSources(assistantMessage.id);
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessage.id
              ? { ...msg, sources }
              : msg
          )
        );
        setCurrentSources(sources);
      } catch {
        // Sources fetch is optional, don't fail the chat
        console.log('Sources not available');
      }
    } catch (error) {
      console.error('Chat error:', error);
      const errorMessage = error instanceof Error && error.message === 'AUTH_REQUIRED'
        ? 'Please sign in to continue chatting.'
        : 'Sorry, I encountered an error. Please check that the backend is running and try again.';
      
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === assistantMessage.id
            ? { ...msg, content: errorMessage }
            : msg
        )
      );
    } finally {
      setIsStreaming(false);
    }
  }, [messages]);

  const clearMessages = useCallback(() => {
    setMessages([]);
    setCurrentSources([]);
  }, []);

  return {
    messages,
    isStreaming,
    currentSources,
    sendMessage,
    clearMessages,
  };
}
