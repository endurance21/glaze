import { cn } from '@/lib/utils';
import { ChatMessage } from '@/lib/api';
import { FileText, ExternalLink } from 'lucide-react';

interface MessageBubbleProps {
  message: ChatMessage;
  isLast: boolean;
  isStreaming: boolean;
  isSelected: boolean;
  onSelect: () => void;
}

export function MessageBubble({ 
  message, 
  isLast, 
  isStreaming, 
  isSelected,
  onSelect 
}: MessageBubbleProps) {
  const isUser = message.role === 'user';
  const hasSources = message.sources && message.sources.length > 0;

  return (
    <div
      className={cn(
        'flex gap-4 animate-fade-in-up',
        isUser ? 'justify-end' : 'justify-start'
      )}
    >
      {!isUser && (
        <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center flex-shrink-0">
          <span className="text-primary-foreground font-bold text-xs">R</span>
        </div>
      )}

      <div className={cn('max-w-[80%] space-y-2', isUser && 'order-first')}>
        <div
          className={cn(
            'px-4 py-3 transition-all',
            isUser ? 'message-user' : 'message-assistant',
            isStreaming && 'animate-pulse-soft'
          )}
        >
          <div className="prose prose-sm dark:prose-invert max-w-none">
            <p className="whitespace-pre-wrap text-sm leading-relaxed m-0">
              {message.content}
              {isStreaming && (
                <span className="inline-block w-1.5 h-4 bg-primary ml-0.5 animate-pulse" />
              )}
            </p>
          </div>
        </div>

        {/* Source citations */}
        {hasSources && !isStreaming && (
          <button
            onClick={onSelect}
            className={cn(
              'flex items-center gap-2 text-xs text-muted-foreground hover:text-foreground transition-colors px-2 py-1 rounded-md',
              isSelected && 'bg-accent text-accent-foreground'
            )}
          >
            <FileText className="w-3 h-3" />
            <span>{message.sources!.length} source{message.sources!.length > 1 ? 's' : ''} used</span>
            <ExternalLink className="w-3 h-3" />
          </button>
        )}
      </div>

      {isUser && (
        <div className="w-8 h-8 rounded-lg bg-secondary flex items-center justify-center flex-shrink-0">
          <span className="text-secondary-foreground font-medium text-xs">U</span>
        </div>
      )}
    </div>
  );
}
