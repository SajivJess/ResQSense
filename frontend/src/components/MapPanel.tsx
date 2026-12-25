// ResQSense Incident Map with Leaflet
// Displays incident clusters, not individual messages
// Marker Size = Report Count, Color = Severity, Fast Lane = Lightning icon

import { useState, useEffect } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, Tooltip, useMap } from 'react-leaflet';
import { Zap, TrendingUp, RefreshCw, AlertTriangle } from 'lucide-react';
import { LocationCluster, FastLaneCase, buildPriorityBoard, getSeverityLevel } from '@/lib/clustering';
import 'leaflet/dist/leaflet.css';

interface MapPanelProps {
  cases?: any[];
  resources?: any[];
}

// Incident marker data structure (from clustering)
interface IncidentMarker {
  incident_id: string;
  location: string;
  lat: number;
  lng: number;
  report_count: number;
  severity_level: 'critical' | 'high' | 'medium' | 'low';
  severity_score: number;
  max_urgency: number;
  dominant_need: string;
  has_fast_lane_case: boolean;
  trend: 'increasing' | 'stable' | 'decreasing';
  needs_breakdown: Record<string, number>;
}

// Severity color mapping
const getSeverityColor = (level: string): string => {
  switch (level) {
    case 'critical': return '#ef4444'; // Red
    case 'high': return '#f97316';     // Orange
    case 'medium': return '#eab308';   // Yellow
    case 'low': return '#22c55e';      // Green
    default: return '#64748b';
  }
};

// Calculate marker radius based on report count
const getMarkerRadius = (reportCount: number): number => {
  if (reportCount >= 6) return 28;
  if (reportCount >= 3) return 22;
  return 16;
};

// Map recenter component
const MapUpdater = ({ center }: { center: [number, number] }) => {
  const map = useMap();
  useEffect(() => {
    map.setView(center, map.getZoom());
  }, [center, map]);
  return null;
};

const MapPanel = ({ cases = [], resources = [] }: MapPanelProps) => {
  const [incidentMarkers, setIncidentMarkers] = useState<IncidentMarker[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedIncident, setSelectedIncident] = useState<string | null>(null);

  // Default center (configurable via VITE_MAP_DEFAULT_LAT / VITE_MAP_DEFAULT_LNG)
  const parsedLat = Number(import.meta.env.VITE_MAP_DEFAULT_LAT);
  const parsedLng = Number(import.meta.env.VITE_MAP_DEFAULT_LNG);
  const defaultCenter: [number, number] = [
    Number.isFinite(parsedLat) && import.meta.env.VITE_MAP_DEFAULT_LAT ? parsedLat : 13.00,
    Number.isFinite(parsedLng) && import.meta.env.VITE_MAP_DEFAULT_LNG ? parsedLng : 80.15,
  ];

  // Helper: Generate stable coordinates from ID hash
  const getStableCoords = (id: string): [number, number] => {
    // Simple hash function to get consistent offset from ID
    let hash = 0;
    for (let i = 0; i < id.length; i++) {
      hash = ((hash << 5) - hash) + id.charCodeAt(i);
      hash = hash & hash; // Convert to 32bit integer
    }
    // Use hash to generate stable offset (-0.05 to +0.05 degrees)
    const latOffset = ((hash % 1000) / 1000 - 0.5) * 0.1;
    const lngOffset = (((hash >> 10) % 1000) / 1000 - 0.5) * 0.1;
    return [defaultCenter[0] + latOffset, defaultCenter[1] + lngOffset];
  };

  // Fetch incident clusters
  useEffect(() => {
    const fetchIncidents = async () => {
      setLoading(true);
      setError(null);
      try {
        const board = await buildPriorityBoard();

        if (!board) {
          setError('No data received from priority board service.');
          setIncidentMarkers([]);
          return;
        }

        // Convert clusters to incident markers
        const markers: IncidentMarker[] = board.clusters.map((cluster: LocationCluster) => {
          // Try to find a matching case with real coordinates
          const matchingCase = cases.find(c => c.location.toLowerCase().includes(cluster.location.toLowerCase()));

          let lat, lng;
          if (matchingCase && matchingCase.coordinates) {
            // Use real geocoded coordinates from the case
            lat = matchingCase.coordinates.lat;
            lng = matchingCase.coordinates.lng;
          } else {
            // Fallback to stable hash-based coordinates
            [lat, lng] = getStableCoords(cluster.cluster_id);
          }

          return {
            incident_id: cluster.cluster_id,
            location: cluster.location,
            lat,
            lng,
            report_count: cluster.report_count,
            severity_level: getSeverityLevel(cluster.severity_score),
            severity_score: cluster.severity_score,
            max_urgency: cluster.max_urgency,
            dominant_need: cluster.dominant_need,
            has_fast_lane_case: false,
            trend: cluster.trend,
            needs_breakdown: cluster.needs_breakdown
          };
        });

        // Add fast lane cases as individual markers
        const fastLaneMarkers: IncidentMarker[] = board.fast_lane.map((fl: FastLaneCase) => {
          const [lat, lng] = getStableCoords(fl.id);
          return {
            incident_id: fl.id,
            location: fl.location,
            lat,
            lng,
            report_count: 1,
            severity_level: 'critical' as const,
            severity_score: 95,
            max_urgency: fl.urgency_score,
            dominant_need: fl.need,
            has_fast_lane_case: true,
            trend: 'stable' as const,
            needs_breakdown: { [fl.need]: 1 }
          };
        });

        setIncidentMarkers([...fastLaneMarkers, ...markers]);
      } catch (err) {
        console.error('Failed to fetch incidents:', err);
        setError('Connection Error: Failed to load incidents. Check Supabase connection.');
        setIncidentMarkers([]);
      } finally {
        setLoading(false);
      }
    };

    fetchIncidents();
    const interval = setInterval(fetchIncidents, 30000);
    return () => clearInterval(interval);
  }, [cases]); // Re-fetch when cases change to update coordinates

  const mapCenter: [number, number] = incidentMarkers.length > 0 ? [incidentMarkers[0].lat, incidentMarkers[0].lng] : defaultCenter;

  return (
    <div className="h-full flex flex-col bg-card">
      {/* Map Header */}
      <div className="p-4 border-b border-border flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground flex items-center gap-2">
            Incident Map
            {error && (
              <span className="text-xs font-normal text-destructive bg-destructive/10 px-2 py-0.5 rounded flex items-center gap-1">
                <AlertTriangle className="w-3 h-3" /> Offline
              </span>
            )}
          </h2>
          <p className="text-sm text-muted-foreground">
            {incidentMarkers.length} incident clusters
          </p>
        </div>
        <div className="flex items-center gap-2">
          {loading && <RefreshCw className="w-4 h-4 animate-spin text-muted-foreground" />}
        </div>
      </div>

      {/* Leaflet Map Container */}
      <div className="flex-1 relative isolate">
        <MapContainer
          center={defaultCenter}
          zoom={11}
          style={{ height: '100%', width: '100%' }}
          className="z-0 relative"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {incidentMarkers.length > 0 && <MapUpdater center={mapCenter} />}

          {/* Incident Markers */}
          {incidentMarkers.map((incident) => (
            <CircleMarker
              key={incident.incident_id}
              center={[incident.lat, incident.lng]}
              radius={getMarkerRadius(incident.report_count)}
              pathOptions={{
                fillColor: getSeverityColor(incident.severity_level),
                color: incident.has_fast_lane_case ? '#fff' : getSeverityColor(incident.severity_level),
                weight: incident.has_fast_lane_case ? 3 : 2,
                opacity: 1,
                fillOpacity: 0.8
              }}
              eventHandlers={{
                click: () => setSelectedIncident(incident.incident_id)
              }}
            >
              {/* Hover Tooltip - Quick Summary */}
              <Tooltip direction="top" offset={[0, -10]} opacity={0.95}>
                <div className="p-2 min-w-[160px]">
                  <div className="font-bold text-sm flex items-center gap-1">
                    {incident.has_fast_lane_case && <Zap className="w-3 h-3 text-yellow-400" />}
                    {incident.location}
                  </div>
                  <div className="text-xs mt-1 space-y-0.5">
                    <div><span className="text-gray-500">Reports:</span> {incident.report_count}</div>
                    <div><span className="text-gray-500">Dominant Need:</span> {incident.dominant_need}</div>
                    <div><span className="text-gray-500">Highest Urgency:</span> {incident.max_urgency}</div>
                  </div>
                </div>
              </Tooltip>

              {/* Click Popup - Full Details */}
              <Popup>
                <div className="p-2 min-w-[200px]">
                  <div className="font-bold text-base flex items-center gap-2 mb-2">
                    {incident.has_fast_lane_case && (
                      <span className="bg-red-500 text-white text-xs px-2 py-0.5 rounded flex items-center gap-1">
                        <Zap className="w-3 h-3" /> FAST LANE
                      </span>
                    )}
                    {incident.location}
                  </div>

                  <div className="space-y-2 text-sm">
                    <div className="grid grid-cols-2 gap-2">
                      <div><span className="text-gray-500 text-xs">Reports:</span> <span className="font-semibold">{incident.report_count}</span></div>
                      <div><span className="text-gray-500 text-xs">Score:</span> <span className="font-semibold">{incident.severity_score}</span></div>
                    </div>
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>

        {/* Legend - NEW DESIGN */}
        <div className="absolute bottom-4 left-4 bg-card/95 backdrop-blur-sm rounded-lg shadow-lg border border-border p-3 z-[1000]">
          <h4 className="text-xs font-semibold text-foreground mb-2">Legend</h4>
          <div className="space-y-1.5 text-xs">
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full" style={{ backgroundColor: '#ef4444' }} />
              <span className="text-muted-foreground">Critical Incident</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full" style={{ backgroundColor: '#f97316' }} />
              <span className="text-muted-foreground">High Impact</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full" style={{ backgroundColor: '#eab308' }} />
              <span className="text-muted-foreground">Medium Impact</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full" style={{ backgroundColor: '#22c55e' }} />
              <span className="text-muted-foreground">Monitoring</span>
            </div>
            <div className="border-t pt-1.5 mt-1.5">
              <div className="flex items-center gap-2 text-muted-foreground">
                <span>○ Size = Report count</span>
              </div>
              <div className="flex items-center gap-2 text-muted-foreground">
                <Zap className="w-3 h-3 text-yellow-400" />
                <span>= Critical individual</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MapPanel;
