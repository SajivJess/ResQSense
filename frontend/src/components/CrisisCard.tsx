import { MapPin, Clock, HelpCircle, AlertTriangle, AlertCircle } from 'lucide-react';
import { CrisisCase } from '@/types/crisis';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';

interface CrisisCardProps {
  crisisCase: CrisisCase;
  onExplainScore: (id: string) => void;
}

const getUrgencyClass = (score: number): string => {
  if (score >= 8) return 'urgency-critical';
  if (score >= 6) return 'urgency-high';
  if (score >= 4) return 'urgency-medium';
  return 'urgency-low';
};

const getUrgencyLabel = (score: number): string => {
  if (score >= 8) return 'Critical';
  if (score >= 6) return 'High';
  if (score >= 4) return 'Medium';
  return 'Low';
};

const getUrgencyIcon = (score: number) => {
  if (score >= 8) return <AlertCircle className="w-3.5 h-3.5" />;
  if (score >= 6) return <AlertTriangle className="w-3.5 h-3.5" />;
  return null;
};

const CrisisCard = ({ crisisCase, onExplainScore }: CrisisCardProps) => {
  const timeSince = (date: Date) => {
    const seconds = Math.floor((new Date().getTime() - date.getTime()) / 1000);
    if (seconds < 60) return `${seconds}s ago`;
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    return `${hours}h ago`;
  };

  return (
    <div className={`crisis-card animate-fade-in ${crisisCase.urgencyScore >= 8 ? 'border-l-4 border-l-destructive' : crisisCase.urgencyScore >= 6 ? 'border-l-4 border-l-warning' : ''}`}>
      {/* Header Row */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          {/* Rank Badge */}
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
            <span className="text-sm font-bold text-primary-foreground">
              {crisisCase.rank}
            </span>
          </div>

          {/* Need & Quantity */}
          <div>
            <h3 className="font-semibold text-foreground leading-tight">
              {crisisCase.need}
            </h3>
            <p className="text-sm text-muted-foreground">
              Qty: {crisisCase.quantity}
            </p>
          </div>
        </div>

        {/* Urgency Badge */}
        <div className={`urgency-badge ${getUrgencyClass(crisisCase.urgencyScore)} flex items-center gap-1`}>
          {getUrgencyIcon(crisisCase.urgencyScore)}
          <span>{getUrgencyLabel(crisisCase.urgencyScore)}</span>
          <span className="font-bold ml-1">{crisisCase.urgencyScore.toFixed(1)}</span>
        </div>
      </div>

      {/* Location Row */}
      <div className="flex items-center gap-2 mb-3 text-sm">
        <MapPin className="w-4 h-4 text-muted-foreground flex-shrink-0" />
        <span className="text-foreground">{crisisCase.location}</span>
        {crisisCase.locationConfidence < 80 && (
          <Tooltip>
            <TooltipTrigger>
              <span className="text-xs px-1.5 py-0.5 bg-warning/15 text-warning rounded">
                ~{crisisCase.locationConfidence}% conf
              </span>
            </TooltipTrigger>
            <TooltipContent>
              <p>Location confidence is below threshold</p>
            </TooltipContent>
          </Tooltip>
        )}
      </div>

      {/* Footer Row */}
      <div className="flex items-center justify-between pt-2 border-t border-border mt-2">
        <div className="flex items-center gap-1 text-xs text-muted-foreground">
          <Clock className="w-3.5 h-3.5" />
          <span>{timeSince(crisisCase.timestamp)}</span>
        </div>

        <div className="flex items-center gap-2">
          {crisisCase.actionRecommendation && (
            <button className={`text-xs px-2 py-1 rounded font-bold flex items-center gap-1
                    ${crisisCase.actionRecommendation.toLowerCase().includes('dispatch') ? 'bg-destructive/10 text-destructive hover:bg-destructive/20' :
                'bg-secondary text-secondary-foreground hover:bg-secondary/80'}`}>
              {crisisCase.actionRecommendation.toLowerCase().includes('dispatch') ? <AlertTriangle className="w-3 h-3" /> : null}
              {crisisCase.actionRecommendation}
            </button>
          )}

          <Tooltip>
            <TooltipTrigger asChild>
              <button
                onClick={() => onExplainScore(crisisCase.id)}
                className="p-1 text-accent hover:text-accent/80 transition-colors"
              >
                <HelpCircle className="w-4 h-4" />
              </button>
            </TooltipTrigger>
            <TooltipContent>
              <p>View AI reasoning</p>
            </TooltipContent>
          </Tooltip>
        </div>
      </div>
    </div>
  );
};
export default CrisisCard;
