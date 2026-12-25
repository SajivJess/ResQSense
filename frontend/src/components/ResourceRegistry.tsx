import { useState } from 'react';
import { Plus, Filter, Package, X, MapPin } from 'lucide-react';
import { Resource, ResourceType } from '@/types/crisis';
import ResourceCard from './ResourceCard';
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

interface ResourceRegistryProps {
  resources: Resource[];
  onAddResource: (resource: Resource) => void;
}

const resourceTypes: { value: ResourceType; label: string }[] = [
  { value: 'ambulance', label: 'Ambulance' },
  { value: 'boat', label: 'Boat' },
  { value: 'food', label: 'Food Supplies' },
  { value: 'medical', label: 'Medical Kit' },
  { value: 'volunteer', label: 'Volunteers' },
  { value: 'shelter', label: 'Shelter' },
  { value: 'water', label: 'Water Tank' },
  { value: 'rescue', label: 'Rescue Equipment' },
];

const ResourceRegistry = ({ resources, onAddResource }: ResourceRegistryProps) => {
  const [showAddForm, setShowAddForm] = useState(false);
  const [filterType, setFilterType] = useState<ResourceType | 'all'>('all');
  const [filterStatus, setFilterStatus] = useState<Resource['status'] | 'all'>('all');
  
  // Form state
  const [formType, setFormType] = useState<ResourceType>('ambulance');
  const [formQuantity, setFormQuantity] = useState('1');
  const [formLat, setFormLat] = useState('28.6139');
  const [formLng, setFormLng] = useState('77.2090');
  const [formStatus, setFormStatus] = useState<Resource['status']>('available');

  const handleAddResource = () => {
    const newResource: Resource = {
      id: `res-${Date.now()}`,
      type: formType,
      quantity: parseInt(formQuantity) || 1,
      coordinates: {
        lat: parseFloat(formLat) || 0,
        lng: parseFloat(formLng) || 0,
      },
      status: formStatus,
    };
    
    onAddResource(newResource);
    setShowAddForm(false);
    resetForm();
  };

  const resetForm = () => {
    setFormType('ambulance');
    setFormQuantity('1');
    setFormLat('28.6139');
    setFormLng('77.2090');
    setFormStatus('available');
  };

  const filteredResources = resources.filter(r => {
    if (filterType !== 'all' && r.type !== filterType) return false;
    if (filterStatus !== 'all' && r.status !== filterStatus) return false;
    return true;
  });

  const getRandomDistance = () => Math.random() * 15 + 0.5;

  return (
    <div className="h-full flex flex-col bg-card border-l border-border">
      {/* Header */}
      <div className="p-4 border-b border-border">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-foreground flex items-center gap-2">
              <Package className="w-5 h-5 text-accent" />
              Resource Registry
            </h2>
            <p className="text-sm text-muted-foreground mt-1">
              {resources.length} resources registered
            </p>
          </div>
          <button
            onClick={() => setShowAddForm(true)}
            className="btn-accent"
          >
            <Plus className="w-4 h-4 mr-2" />
            Add Resource
          </button>
        </div>
      </div>

      {/* Add Resource Form */}
      {showAddForm && (
        <div className="p-4 border-b border-border bg-muted/30 animate-fade-in">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-medium text-foreground">New Resource</h3>
            <button
              onClick={() => { setShowAddForm(false); resetForm(); }}
              className="p-1 rounded hover:bg-muted transition-colors"
            >
              <X className="w-4 h-4 text-muted-foreground" />
            </button>
          </div>
          
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium text-muted-foreground mb-1 block">
                  Resource Type
                </label>
                <Select value={formType} onValueChange={(v) => setFormType(v as ResourceType)}>
                  <SelectTrigger className="w-full">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {resourceTypes.map(type => (
                      <SelectItem key={type.value} value={type.value}>
                        {type.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              
              <div>
                <label className="text-xs font-medium text-muted-foreground mb-1 block">
                  Quantity
                </label>
                <input
                  type="number"
                  value={formQuantity}
                  onChange={(e) => setFormQuantity(e.target.value)}
                  min="1"
                  className="input-crisis py-2"
                />
              </div>
            </div>
            
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block flex items-center gap-1">
                <MapPin className="w-3 h-3" />
                Location (Lat, Lng)
              </label>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="text"
                  value={formLat}
                  onChange={(e) => setFormLat(e.target.value)}
                  placeholder="Latitude"
                  className="input-crisis py-2"
                />
                <input
                  type="text"
                  value={formLng}
                  onChange={(e) => setFormLng(e.target.value)}
                  placeholder="Longitude"
                  className="input-crisis py-2"
                />
              </div>
            </div>
            
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block">
                Status
              </label>
              <Select value={formStatus} onValueChange={(v) => setFormStatus(v as Resource['status'])}>
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="available">Available</SelectItem>
                  <SelectItem value="busy">Busy</SelectItem>
                  <SelectItem value="dispatched">Dispatched</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <button onClick={handleAddResource} className="btn-primary w-full">
              Add Resource
            </button>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="p-4 border-b border-border">
        <div className="flex items-center gap-2 mb-3">
          <Filter className="w-4 h-4 text-muted-foreground" />
          <span className="text-sm font-medium text-foreground">Filters</span>
        </div>
        <div className="flex gap-2">
          <Select value={filterType} onValueChange={(v) => setFilterType(v as ResourceType | 'all')}>
            <SelectTrigger className="flex-1">
              <SelectValue placeholder="All Types" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              {resourceTypes.map(type => (
                <SelectItem key={type.value} value={type.value}>
                  {type.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          
          <Select value={filterStatus} onValueChange={(v) => setFilterStatus(v as Resource['status'] | 'all')}>
            <SelectTrigger className="flex-1">
              <SelectValue placeholder="All Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="available">Available</SelectItem>
              <SelectItem value="busy">Busy</SelectItem>
              <SelectItem value="dispatched">Dispatched</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* Resource List */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 scrollbar-thin">
        {filteredResources.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <Package className="w-10 h-10 mx-auto mb-3 opacity-30" />
            <p className="text-sm">No resources found</p>
            <p className="text-xs">Add resources or adjust filters</p>
          </div>
        ) : (
          filteredResources.map(resource => (
            <ResourceCard
              key={resource.id}
              resource={resource}
              nearestCaseDistance={getRandomDistance()}
            />
          ))
        )}
      </div>
    </div>
  );
};

export default ResourceRegistry;
