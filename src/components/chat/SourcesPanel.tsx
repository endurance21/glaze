import { X, FileText, ExternalLink } from 'lucide-react';
import { Source } from '@/lib/api';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';

interface SourcesPanelProps {
  sources: Source[];
  isOpen: boolean;
  onClose: () => void;
}

export function SourcesPanel({ sources, isOpen, onClose }: SourcesPanelProps) {
  if (!isOpen) return null;

  return (
    <div className="w-80 border-l border-border bg-card flex flex-col animate-slide-in-right">
      <div className="flex items-center justify-between p-4 border-b border-border">
        <h3 className="font-medium text-sm">Sources Used</h3>
        <Button variant="ghost" size="icon" className="h-8 w-8" onClick={onClose}>
          <X className="w-4 h-4" />
        </Button>
      </div>

      <div className="flex-1 overflow-y-auto scrollbar-thin p-4 space-y-3">
        {sources.length === 0 ? (
          <p className="text-sm text-muted-foreground text-center py-8">
            No sources available for this message
          </p>
        ) : (
          sources.map((source, index) => (
            <div
              key={source.id}
              className="p-3 rounded-lg border border-border bg-background hover:bg-accent/50 transition-colors"
            >
              <div className="flex items-start gap-3 mb-2">
                <div className="w-6 h-6 rounded bg-accent flex items-center justify-center flex-shrink-0">
                  <FileText className="w-3 h-3 text-accent-foreground" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-medium truncate">{source.document}</p>
                  {source.page && (
                    <p className="text-xs text-muted-foreground">Page {source.page}</p>
                  )}
                </div>
                <span className="text-xs text-muted-foreground flex-shrink-0">
                  {Math.round(source.score * 100)}%
                </span>
              </div>
              <p className="text-xs text-muted-foreground line-clamp-3">
                {source.content}
              </p>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
