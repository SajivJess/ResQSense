import { useState, useCallback, useEffect } from 'react';
import Header from '@/components/Header';
import CrisisInputPanel from '@/components/CrisisInputPanel';
import MapPanel from '@/components/MapPanel';
import ResourceRegistry from '@/components/ResourceRegistry';
import SummaryBar from '@/components/SummaryBar';
import PriorityBoard from '@/components/PriorityBoard';
import CaseDetailPanel from '@/components/CaseDetailPanel';
import { CrisisCase, Resource, DashboardStats } from '@/types/crisis';
import { healthCheck } from '@/lib/api';
import {
  getCrisisCases,
  getResources,
  createCrisisCase,
  createResource,
  deleteCrisisCase,
  dbToCrisisCase,
  dbToResource,
  crisisCaseToDb,
  resourceToDb,
  subscribeToCrisisCases,
  subscribeToResources
} from '@/lib/supabase';

type NavItem = 'dashboard' | 'cases' | 'resources' | 'map';

const Index = () => {
  const [activeNav, setActiveNav] = useState<NavItem>('dashboard');
  const [cases, setCases] = useState<CrisisCase[]>([]);
  const [resources, setResources] = useState<Resource[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);
  const [backendConnected, setBackendConnected] = useState(false);
  const [dbConnected, setDbConnected] = useState(false);

  // Check backend connection and fetch data from Supabase on mount
  useEffect(() => {
    // Check GRASP backend
    healthCheck()
      .then(() => setBackendConnected(true))
      .catch(() => setBackendConnected(false));

    // Fetch data from Supabase
    const fetchData = async () => {
      try {
        const [casesData, resourcesData] = await Promise.all([
          getCrisisCases(),
          getResources()
        ]);
        setCases(casesData.map(dbToCrisisCase));
        setResources(resourcesData.map(dbToResource));
        setDbConnected(true);
      } catch (err) {
        console.error('Failed to fetch from Supabase:', err);
        setDbConnected(false);
      }
    };
    fetchData();

    // Subscribe to realtime updates
    const casesChannel = subscribeToCrisisCases((payload) => {
      console.log('Crisis case change:', payload);
      if (payload.eventType === 'INSERT') {
        setCases(prev => [...prev, dbToCrisisCase(payload.new)]);
      } else if (payload.eventType === 'UPDATE') {
        setCases(prev => prev.map(c =>
          c.id === payload.new.id ? dbToCrisisCase(payload.new) : c
        ));
      } else if (payload.eventType === 'DELETE') {
        setCases(prev => prev.filter(c => c.id !== payload.old.id));
      }
    });

    const resourcesChannel = subscribeToResources((payload) => {
      console.log('Resource change:', payload);
      if (payload.eventType === 'INSERT') {
        setResources(prev => [...prev, dbToResource(payload.new)]);
      } else if (payload.eventType === 'UPDATE') {
        setResources(prev => prev.map(r =>
          r.id === payload.new.id ? dbToResource(payload.new) : r
        ));
      } else if (payload.eventType === 'DELETE') {
        setResources(prev => prev.filter(r => r.id !== payload.old.id));
      }
    });

    return () => {
      casesChannel.unsubscribe();
      resourcesChannel.unsubscribe();
    };
  }, []);

  // Save new case to Supabase
  const handleAddCase = useCallback(async (newCase: CrisisCase) => {
    try {
      const dbCase = await createCrisisCase(crisisCaseToDb(newCase));
      const savedCase = dbToCrisisCase(dbCase);
      setCases(prev => [...prev, savedCase]);

      // Auto-open sidebar for the newly added case
      setSelectedCaseId(savedCase.id);
    } catch (err) {
      console.error('Failed to save case:', err);
      // Still add locally if DB fails
      setCases(prev => [...prev, newCase]);

      // Auto-open sidebar even if DB save failed
      setSelectedCaseId(newCase.id);
    }
  }, []);

  // Save new resource to Supabase
  const handleAddResource = useCallback(async (newResource: Resource) => {
    try {
      const dbResource = await createResource(resourceToDb(newResource));
      setResources(prev => [...prev, dbToResource(dbResource)]);
    } catch (err) {
      console.error('Failed to save resource:', err);
      setResources(prev => [...prev, newResource]);
    }
  }, []);

  // Delete case from database and state
  const handleDeleteCase = useCallback(async (id: string) => {
    try {
      await deleteCrisisCase(id);
      setCases(prev => prev.filter(c => c.id !== id));
      setSelectedCaseId(null); // Close the detail panel
    } catch (err) {
      console.error('Failed to delete case:', err);
      alert('Failed to delete case. Please try again.');
    }
  }, []);

  const handleExplainScore = useCallback((id: string) => {
    setSelectedCaseId(id);
  }, []);

  const selectedCase = cases.find(c => c.id === selectedCaseId) || null;

  // Calculate stats
  const stats: DashboardStats = {
    totalActiveCases: cases.filter(c => c.status === 'active').length,
    totalResources: resources.filter(r => r.status === 'available').length,
    matchedCases: cases.filter(c => c.status === 'matched').length,
    pendingReview: cases.filter(c => c.urgencyScore < 5).length,
    ambiguousLocations: cases.filter(c => c.locationConfidence < 80).length,
    systemConfidence: backendConnected ? 95 : 0,
  };

  const renderMainContent = () => {
    switch (activeNav) {
      case 'dashboard':
        return (
          <div className="flex-1 flex overflow-hidden">
            {/* Left Panel - Crisis Input */}
            <div className="w-[380px] flex-shrink-0">
              <CrisisInputPanel
                cases={cases}
                onAddCase={handleAddCase}
                onExplainScore={handleExplainScore}
              />
            </div>

            {/* Center - Map */}
            <div className="flex-1">
              <MapPanel cases={cases} resources={resources} />
            </div>

            {/* Right Panel - Priority Board */}
            <div className="w-[340px] flex-shrink-0">
              <PriorityBoard />
            </div>
          </div>
        );
      case 'cases':
        return (
          <div className="flex-1 p-6">
            <div className="max-w-4xl mx-auto">
              <h2 className="text-2xl font-bold text-foreground mb-6">All Crisis Cases</h2>
              <div className="space-y-4">
                {cases.map((c, i) => (
                  <div key={c.id} className="crisis-card" onClick={() => handleExplainScore(c.id)}>
                    <div className="flex items-center justify-between cursor-pointer hover:bg-muted/50 p-2 rounded transition-colors">
                      <div className="flex items-center gap-4">
                        <div className="w-10 h-10 rounded-full bg-primary flex items-center justify-center">
                          <span className="text-lg font-bold text-primary-foreground">{i + 1}</span>
                        </div>
                        <div>
                          <h3 className="font-semibold text-foreground">{c.need}</h3>
                          <p className="text-sm text-muted-foreground">{c.location}</p>
                        </div>
                      </div>
                      <div className={`urgency-badge ${c.urgencyScore >= 8 ? 'urgency-critical' :
                        c.urgencyScore >= 6 ? 'urgency-high' : 'urgency-medium'
                        }`}>
                        Score: {c.urgencyScore.toFixed(1)}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        );
      case 'resources':
        return (
          <div className="flex-1 p-6">
            <ResourceRegistry
              resources={resources}
              onAddResource={handleAddResource}
            />
          </div>
        );
      case 'map':
        return (
          <div className="flex-1">
            <MapPanel cases={cases} resources={resources} />
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <div className="h-screen flex flex-col bg-background relative overflow-hidden">
      {/* Header */}
      <Header activeNav={activeNav} onNavChange={setActiveNav} />

      {/* Main Content */}
      {renderMainContent()}

      {/* Summary Bar */}
      <SummaryBar stats={stats} />

      {/* Case Detail Panel (Right Drawer) */}
      <div className={`fixed inset-0 z-50 transition-opacity duration-300 ${selectedCaseId ? 'opacity-100 pointer-events-auto' : 'opacity-0 pointer-events-none'}`}>
        <div className="absolute inset-0 bg-background/80 backdrop-blur-sm" onClick={() => setSelectedCaseId(null)} />
        <div className={`absolute inset-y-0 right-0 transform transition-transform duration-300 ${selectedCaseId ? 'translate-x-0' : 'translate-x-full'}`}>
          <CaseDetailPanel
            c={selectedCase}
            onClose={() => setSelectedCaseId(null)}
            onAddToIncident={(id) => console.log("Add to incident", id)}
            onRequestClarification={(id) => console.log("Request clarification", id)}
            onOverride={(id) => console.log("Override", id)}
            onDelete={handleDeleteCase}
          />
        </div>
      </div>
    </div>
  );
};

export default Index;
