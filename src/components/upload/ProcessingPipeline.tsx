import { FileText, Globe, CheckCircle2, Loader2, AlertCircle, X } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Document, ProcessingStage } from '@/hooks/useDocuments';
import { Progress } from '@/components/ui/progress';
import { Button } from '@/components/ui/button';

interface ProcessingPipelineProps {
  documents: Document[];
  onRemove: (id: string) => void;
}

const stages: { key: ProcessingStage; label: string }[] = [
  { key: 'uploading', label: 'Uploading' },
  { key: 'chunking', label: 'Chunking' },
  { key: 'embedding', label: 'Embedding & Storing' },
  { key: 'ready', label: 'Ready' },
];

function getStageIndex(stage: ProcessingStage): number {
  const index = stages.findIndex((s) => s.key === stage);
  return index === -1 ? 0 : index;
}

function DocumentCard({ document, onRemove }: { document: Document; onRemove: () => void }) {
  const currentStageIndex = getStageIndex(document.stage);
  const isError = document.stage === 'error';
  const isReady = document.stage === 'ready';

  return (
    <div className={cn(
      'p-4 rounded-xl border bg-card transition-all animate-fade-in',
      isError && 'border-destructive/50 bg-destructive/5',
      isReady && 'border-success/50 bg-success/5'
    )}>
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className={cn(
            'w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0',
            isError ? 'bg-destructive/10' : isReady ? 'bg-success/10' : 'bg-accent'
          )}>
            {document.type === 'pdf' ? (
              <FileText className={cn(
                'w-5 h-5',
                isError ? 'text-destructive' : isReady ? 'text-success' : 'text-primary'
              )} />
            ) : (
              <Globe className={cn(
                'w-5 h-5',
                isError ? 'text-destructive' : isReady ? 'text-success' : 'text-primary'
              )} />
            )}
          </div>
          <div className="min-w-0">
            <p className="font-medium text-sm truncate">{document.name}</p>
            <p className="text-xs text-muted-foreground">
              {isError 
                ? document.error 
                : isReady 
                ? 'Ready to chat' 
                : document.message || 'Processing...'}
            </p>
          </div>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="h-8 w-8 flex-shrink-0"
          onClick={onRemove}
        >
          <X className="w-4 h-4" />
        </Button>
      </div>

      {!isError && !isReady && (
        <div className="space-y-2">
          <Progress value={document.progress} className="h-1.5" />
          <div className="flex justify-between">
            {stages.slice(0, -1).map((stage, index) => (
              <div
                key={stage.key}
                className={cn(
                  'flex items-center gap-1 text-xs',
                  index < currentStageIndex
                    ? 'text-success'
                    : index === currentStageIndex
                    ? 'text-primary font-medium'
                    : 'text-muted-foreground'
                )}
              >
                {index < currentStageIndex ? (
                  <CheckCircle2 className="w-3 h-3" />
                ) : index === currentStageIndex ? (
                  <Loader2 className="w-3 h-3 animate-spin" />
                ) : (
                  <div className="w-3 h-3 rounded-full border border-current" />
                )}
                <span className="hidden sm:inline">{stage.label}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {isReady && (
        <div className="flex items-center gap-2 text-success text-sm">
          <CheckCircle2 className="w-4 h-4" />
          <span>Document indexed successfully</span>
        </div>
      )}

      {isError && (
        <div className="flex items-center gap-2 text-destructive text-sm">
          <AlertCircle className="w-4 h-4" />
          <span>{document.error || 'Processing failed'}</span>
        </div>
      )}
    </div>
  );
}

export function ProcessingPipeline({ documents, onRemove }: ProcessingPipelineProps) {
  if (documents.length === 0) return null;

  return (
    <div className="w-full max-w-2xl mx-auto space-y-3">
      <h3 className="text-sm font-medium text-muted-foreground mb-4">Documents</h3>
      {documents.map((doc) => (
        <DocumentCard key={doc.id} document={doc} onRemove={() => onRemove(doc.id)} />
      ))}
    </div>
  );
}
