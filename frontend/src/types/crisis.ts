export interface CrisisCase {
  id: string;
  rank: number;
  need: string;
  quantity: number;
  quantityRaw?: string; // Original quantity string (e.g., "family", "5 people")
  location: string;
  coordinates: { lat: number; lng: number };
  urgencyScore: number;
  locationConfidence: number;
  timestamp: Date;
  status: 'active' | 'matched' | 'resolved';
  explanation?: string;
  actionRecommendation?: string;
  escalationLevel?: string;
}

export interface Resource {
  id: string;
  type: ResourceType;
  quantity: number;
  coordinates: { lat: number; lng: number };
  status: 'available' | 'busy' | 'dispatched';
  assignedTo?: string;
}

export type ResourceType =
  | 'ambulance'
  | 'boat'
  | 'food'
  | 'medical'
  | 'volunteer'
  | 'shelter'
  | 'water'
  | 'rescue';

export interface MapCluster {
  id: string;
  type: 'crisis' | 'resource';
  count: number;
  avgUrgency?: number;
  coordinates: { lat: number; lng: number };
}

export interface DashboardStats {
  totalActiveCases: number;
  totalResources: number;
  matchedCases: number;
  pendingReview: number;
  ambiguousLocations: number;
  systemConfidence: number;
}
