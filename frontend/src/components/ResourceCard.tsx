import { 
  Ambulance, 
  Ship, 
  UtensilsCrossed, 
  Stethoscope, 
  Users, 
  Home, 
  Droplets, 
  LifeBuoy,
  MapPin,
  MoreVertical
} from 'lucide-react';
import { Resource, ResourceType } from '@/types/crisis';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';

interface ResourceCardProps {
  resource: Resource;
  nearestCaseDistance?: number;
}

const resourceIcons: Record<ResourceType, React.ReactNode> = {
  ambulance: <Ambulance className="w-5 h-5" />,
  boat: <Ship className="w-5 h-5" />,
  food: <UtensilsCrossed className="w-5 h-5" />,
  medical: <Stethoscope className="w-5 h-5" />,
  volunteer: <Users className="w-5 h-5" />,
  shelter: <Home className="w-5 h-5" />,
  water: <Droplets className="w-5 h-5" />,
  rescue: <LifeBuoy className="w-5 h-5" />,
};

const resourceLabels: Record<ResourceType, string> = {
  ambulance: 'Ambulance',
  boat: 'Boat',
  food: 'Food Supplies',
  medical: 'Medical Kit',
  volunteer: 'Volunteers',
  shelter: 'Shelter',
  water: 'Water Tank',
  rescue: 'Rescue Equipment',
};

const getStatusClass = (status: Resource['status']): string => {
  switch (status) {
    case 'available': return 'resource-available';
    case 'busy': return 'resource-busy';
    case 'dispatched': return 'resource-dispatched';
    default: return '';
  }
};

const ResourceCard = ({ resource, nearestCaseDistance }: ResourceCardProps) => {
  return (
    <div className="crisis-card hover:shadow-resource">
      <div className="flex items-start justify-between">
        {/* Icon & Type */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-accent/10 flex items-center justify-center text-accent">
            {resourceIcons[resource.type]}
          </div>
          <div>
            <h4 className="font-medium text-foreground">
              {resourceLabels[resource.type]}
            </h4>
            <p className="text-sm text-muted-foreground">
              Qty: {resource.quantity}
            </p>
          </div>
        </div>

        {/* Status Badge & Menu */}
        <div className="flex items-center gap-2">
          <span className={`urgency-badge ${getStatusClass(resource.status)} capitalize`}>
            {resource.status}
          </span>
          <button className="p-1 rounded hover:bg-muted transition-colors">
            <MoreVertical className="w-4 h-4 text-muted-foreground" />
          </button>
        </div>
      </div>

      {/* Location */}
      <div className="mt-3 flex items-center gap-2 text-sm text-muted-foreground">
        <MapPin className="w-4 h-4" />
        <span>
          {resource.coordinates.lat.toFixed(4)}, {resource.coordinates.lng.toFixed(4)}
        </span>
      </div>

      {/* Distance to nearest case */}
      {nearestCaseDistance !== undefined && (
        <div className="mt-2 pt-2 border-t border-border">
          <Tooltip>
            <TooltipTrigger asChild>
              <div className="text-xs text-muted-foreground flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-destructive/60" />
                <span>Nearest case: <strong className="text-foreground">{nearestCaseDistance.toFixed(1)} km</strong></span>
              </div>
            </TooltipTrigger>
            <TooltipContent>
              <p>Distance to closest active crisis case</p>
            </TooltipContent>
          </Tooltip>
        </div>
      )}
    </div>
  );
};

export default ResourceCard;
