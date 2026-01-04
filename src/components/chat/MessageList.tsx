import { useRef, useEffect } from 'react';
import { cn } from '@/lib/utils';
import { ChatMessage } from '@/lib/api';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';

interface MessageListProps {
  messages: ChatMessage[];
  isStreaming: boolean;
  onSelectMessage?: (messageId: string) => void;
  selectedMessageId?: string;
}

export function MessageList({ 
  messages, 
  isStreaming, 
  onSelectMessage,
  selectedMessageId 
}: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  if (messages.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="text-center max-w-md">
          <div className="w-16 h-16 rounded-2xl bg-accent flex items-center justify-center mx-auto mb-6">
            <span className="text-3xl">💬</span>
          </div>
          <h3 className="text-lg font-medium text-foreground mb-2">
            Ready to Chat
          </h3>
          <p className="text-muted-foreground text-sm">
            Ask questions about your uploaded documents. I'll find relevant information and provide answers with source citations.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto scrollbar-thin p-6 min-h-0">
      <div className="max-w-3xl mx-auto space-y-6">
        {messages.map((message, index) => (
          <MessageBubble
            key={message.id}
            message={message}
            isLast={index === messages.length - 1}
            isStreaming={isStreaming && index === messages.length - 1 && message.role === 'assistant'}
            isSelected={selectedMessageId === message.id}
            onSelect={() => onSelectMessage?.(message.id)}
          />
        ))}
        {isStreaming && messages[messages.length - 1]?.role === 'user' && (
          <TypingIndicator />
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
