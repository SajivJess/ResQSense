import { 
  AlertTriangle, 
  Package, 
  CheckCircle2, 
  AlertCircle, 
  MapPin, 
  Activity 
} from 'lucide-react';
import { DashboardStats } from '@/types/crisis';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';

interface SummaryBarProps {
  stats: DashboardStats;
}

const SummaryBar = ({ stats }: SummaryBarProps) => {
  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 90) return 'text-success';
    if (confidence >= 70) return 'text-warning';
    return 'text-destructive';
  };

  return (
    <div className="h-16 bg-primary border-t border-primary/20 px-6 flex items-center justify-between">
      <div className="flex items-center gap-8">
        {/* Active Cases */}
        <Tooltip>
          <TooltipTrigger asChild>
            <div className="flex items-center gap-3 cursor-help">
              <div className="w-10 h-10 rounded-lg bg-destructive/20 flex items-center justify-center">
                <AlertTriangle className="w-5 h-5 text-destructive" />
              </div>
              <div>
                <p className="text-2xl font-bold text-primary-foreground">{stats.totalActiveCases}</p>
                <p className="text-xs text-primary-foreground/60">Active Cases</p>
              </div>
            </div>
          </TooltipTrigger>
          <TooltipContent>
            <p>Total crisis cases requiring attention</p>
          </TooltipContent>
        </Tooltip>

        {/* Total Resources */}
        <Tooltip>
          <TooltipTrigger asChild>
            <div className="flex items-center gap-3 cursor-help">
              <div className="w-10 h-10 rounded-lg bg-accent/20 flex items-center justify-center">
                <Package className="w-5 h-5 text-accent" />
              </div>
              <div>
                <p className="text-2xl font-bold text-primary-foreground">{stats.totalResources}</p>
                <p className="text-xs text-primary-foreground/60">Available Resources</p>
              </div>
            </div>
          </TooltipTrigger>
          <TooltipContent>
            <p>Total registered resources ready for dispatch</p>
          </TooltipContent>
        </Tooltip>

        {/* Matched Cases */}
        <Tooltip>
          <TooltipTrigger asChild>
            <div className="flex items-center gap-3 cursor-help">
              <div className="w-10 h-10 rounded-lg bg-success/20 flex items-center justify-center">
                <CheckCircle2 className="w-5 h-5 text-success" />
              </div>
              <div>
                <p className="text-2xl font-bold text-primary-foreground">{stats.matchedCases}</p>
                <p className="text-xs text-primary-foreground/60">Matched</p>
              </div>
            </div>
          </TooltipTrigger>
          <TooltipContent>
            <p>Cases successfully matched to resources</p>
          </TooltipContent>
        </Tooltip>

        {/* Pending Review */}
        <Tooltip>
          <TooltipTrigger asChild>
            <div className="flex items-center gap-3 cursor-help">
              <div className="w-10 h-10 rounded-lg bg-warning/20 flex items-center justify-center">
                <AlertCircle className="w-5 h-5 text-warning" />
              </div>
              <div>
                <p className="text-2xl font-bold text-primary-foreground">{stats.pendingReview}</p>
                <p className="text-xs text-primary-foreground/60">Pending Review</p>
              </div>
            </div>
          </TooltipTrigger>
          <TooltipContent>
            <p>Cases requiring manual operator review</p>
          </TooltipContent>
        </Tooltip>

        {/* Ambiguous Locations */}
        <Tooltip>
          <TooltipTrigger asChild>
            <div className="flex items-center gap-3 cursor-help">
              <div className="w-10 h-10 rounded-lg bg-muted flex items-center justify-center">
                <MapPin className="w-5 h-5 text-muted-foreground" />
              </div>
              <div>
                <p className="text-2xl font-bold text-primary-foreground">{stats.ambiguousLocations}</p>
                <p className="text-xs text-primary-foreground/60">Ambiguous Loc.</p>
              </div>
            </div>
          </TooltipTrigger>
          <TooltipContent>
            <p>Cases with uncertain location data</p>
          </TooltipContent>
        </Tooltip>
      </div>

      {/* System Confidence */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <Activity className="w-5 h-5 text-primary-foreground/60" />
          <span className="text-sm text-primary-foreground/60">System Confidence</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-32 h-2 bg-primary-foreground/20 rounded-full overflow-hidden">
            <div 
              className={`h-full rounded-full transition-all duration-500 ${
                stats.systemConfidence >= 90 ? 'bg-success' :
                stats.systemConfidence >= 70 ? 'bg-warning' : 'bg-destructive'
              }`}
              style={{ width: `${stats.systemConfidence}%` }}
            />
          </div>
          <span className={`text-lg font-bold ${getConfidenceColor(stats.systemConfidence)}`}>
            {stats.systemConfidence}%
          </span>
        </div>
      </div>
    </div>
  );
};

export default SummaryBar;
