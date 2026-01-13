import { FileText, Globe, CheckCircle2, Loader2, AlertCircle, X } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Document, ProcessingStage } from '@/hooks/useDocuments';
import { Progress } from '@/components/ui/progress';
import { Button } from '@/components/ui/button';

interface ProcessingPipelineProps {
  documents: Document[];
  onRemove: (id: string) => void;
}

function DocumentCard({ document, onRemove }: { document: Document; onRemove: () => void }) {
  const isError = document.stage === 'error';
  const isReady = document.stage === 'ready';
  const isProcessing = !isError && !isReady;

  return (
    <div className={cn(
      'p-3 rounded-lg border bg-card transition-all',
      isError && 'border-destructive/30',
      isReady && 'border-success/30'
    )}>
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0 flex-1">
          <div className={cn(
            'w-8 h-8 rounded-md flex items-center justify-center flex-shrink-0',
            isError ? 'bg-destructive/10' : isReady ? 'bg-success/10' : 'bg-accent'
          )}>
            {document.type === 'pdf' ? (
              <FileText className={cn(
                'w-4 h-4',
                isError ? 'text-destructive' : isReady ? 'text-success' : 'text-primary'
              )} />
            ) : (
              <Globe className={cn(
                'w-4 h-4',
                isError ? 'text-destructive' : isReady ? 'text-success' : 'text-primary'
              )} />
            )}
          </div>
          <div className="min-w-0 flex-1">
            <p className="font-medium text-sm truncate">{document.name}</p>
            {isProcessing && (
              <div className="flex items-center gap-2 mt-1">
                <Loader2 className="w-3 h-3 text-primary animate-spin" />
                <p className="text-xs text-muted-foreground">
                  {document.message || 'Processing...'}
                </p>
              </div>
            )}
            {isReady && (
              <p className="text-xs text-success mt-1">Ready</p>
            )}
            {isError && (
              <p className="text-xs text-destructive mt-1 truncate">
                {document.error || 'Failed'}
              </p>
            )}
          </div>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7 flex-shrink-0"
          onClick={onRemove}
        >
          <X className="w-3.5 h-3.5" />
        </Button>
      </div>

      {isProcessing && (
        <div className="mt-2">
          <Progress value={document.progress} className="h-1" />
        </div>
      )}
    </div>
  );
}

export function ProcessingPipeline({ documents, onRemove }: ProcessingPipelineProps) {
  if (documents.length === 0) return null;

  return (
    <div className="w-full max-w-2xl mx-auto space-y-2">
      {documents.map((doc) => (
        <DocumentCard key={doc.id} document={doc} onRemove={() => onRemove(doc.id)} />
      ))}
    </div>
  );
}
