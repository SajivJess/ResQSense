import { useState } from 'react';
import { Send, Loader2, Sparkles, AlertTriangle, Brain } from 'lucide-react';
import { CrisisCase } from '@/types/crisis';
import CrisisCard from './CrisisCard';
import { analyzeMessage, mapNeedToDisplay, parseQuantity, normalizeUrgency, formatPeopleCount, GraspAnalysisResult } from '@/lib/api';
import { createRawReport, createExtractedEntities, markReportProcessed, createAnalysisLog } from '@/lib/supabase';
import { geocodeLocation } from '@/lib/geocoding';

interface CrisisInputPanelProps {
  cases: CrisisCase[];
  onAddCase: (newCase: CrisisCase) => void;
  onExplainScore: (id: string) => void;
}

const CrisisInputPanel = ({ cases, onAddCase, onExplainScore }: CrisisInputPanelProps) => {
  const [message, setMessage] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [extractedData, setExtractedData] = useState<Partial<CrisisCase> | null>(null);
  const [analysisResult, setAnalysisResult] = useState<GraspAnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [currentReportId, setCurrentReportId] = useState<string | null>(null);

  const analyzeInput = async () => {
    if (!message.trim()) return;

    setIsProcessing(true);
    setError(null);

    try {
      // Step 1: Save raw report to Supabase (traceability)
      let reportId: string | null = null;
      try {
        const rawReport = await createRawReport({
          raw_text: message,
          sender_id: 'dashboard',
          channel: 'web_dashboard'
        });
        reportId = rawReport.id;
        setCurrentReportId(reportId);
      } catch (dbErr) {
        console.warn('Could not save raw report:', dbErr);
      }

      // Step 2: Call GRASP multi-agent backend
      const result = await analyzeMessage(message);
      setAnalysisResult(result);

      // Step 3: Save analysis log and extracted entities
      if (reportId && result) {
        try {
          // 3a. Save full analysis log (TRACEABILITY)
          await createAnalysisLog({
            raw_input: message,
            crisis_case_id: null,
            extracted_need: result.need,
            extracted_quantity: result.quantity,
            extracted_location: result.location,
            urgency_score: result.urgency,
            confidence: result.confidence,
            gatekeeper_result: result.gatekeeper,
            semantic_output: result.raw_semantic,
            decision_output: result.raw_decision,
            matched_resources: result.matched_resources,
            full_narrative: result.explanation?.full_narrative,
            urgency_explanation: result.explanation?.urgency_explanation,
            warnings: result.warnings,
            blocked_inferences: result.blocked_inferences
          });

          // 3b. Save extracted entities (NER visualizer)
          await createExtractedEntities({
            raw_report_id: reportId,
            place: result.location,
            needs: { primary: result.need, secondary: result.secondary_needs },
            people_count: result.quantity,
            urgency_cues: result.raw_semantic?.urgency_cues, // Save cues too
            conditions: result.raw_semantic?.conditions // If available
          });

          await markReportProcessed(reportId);
        } catch (dbErr) {
          console.warn('Could not save analysis logs:', dbErr);
        }
      }

      // Step 4: Geocode location to get real coordinates
      let coordinates = { lat: 13.00, lng: 80.15 }; // Default Chennai center

      if (result.location) {
        console.log('Geocoding location:', result.location);
        const geoResult = await geocodeLocation(result.location);

        if (geoResult) {
          coordinates = { lat: geoResult.lat, lng: geoResult.lng };
          console.log('Geocoded coordinates:', coordinates);
        } else {
          console.warn('Geocoding failed, using default coordinates');
        }
      }

      // Step 5: Transform GRASP output to CrisisCase format
      const extraction: Partial<CrisisCase> = {
        need: mapNeedToDisplay(result.need),
        quantity: parseQuantity(result.quantity),
        quantityRaw: result.quantity, // Store original for smart formatting
        location: result.location || 'Unknown Location',
        coordinates,
        urgencyScore: normalizeUrgency(result.urgency),
        locationConfidence: Math.round(result.confidence * 100),
        explanation: result.dispatcher_summary,
        actionRecommendation: result.assignment_recommendations?.[0],
        escalationLevel: result.escalation_level,
      };

      setExtractedData(extraction);
    } catch (err) {
      console.error('Error analyzing message:', err);
      setError('Failed to analyze message. Is the backend running?');
    } finally {
      setIsProcessing(false);
    }
  };

  const confirmCase = () => {
    if (!extractedData) return;

    const newCase: CrisisCase = {
      id: `case -${Date.now()} `,
      rank: cases.length + 1,
      need: extractedData.need || 'Unknown',
      quantity: extractedData.quantity || 1,
      location: extractedData.location || 'Unknown',
      coordinates: extractedData.coordinates || { lat: 0, lng: 0 },
      urgencyScore: extractedData.urgencyScore || 5,
      locationConfidence: extractedData.locationConfidence || 50,
      timestamp: new Date(),
      status: 'active',
      explanation: extractedData.explanation,
      actionRecommendation: extractedData.actionRecommendation,
      escalationLevel: extractedData.escalationLevel,
    };

    onAddCase(newCase);
    setMessage('');
    setExtractedData(null);
    setAnalysisResult(null);
  };

  return (
    <div className="h-full flex flex-col bg-card border-r border-border">
      {/* Header */}
      <div className="p-4 border-b border-border">
        <h2 className="text-lg font-semibold text-foreground flex items-center gap-2">
          <AlertTriangle className="w-5 h-5 text-destructive" />
          Crisis Input
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          Enter crisis messages for AI extraction
        </p>
      </div>

      {/* Input Section */}
      <div className="p-4 border-b border-border">
        <textarea
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Enter crisis message... (e.g., 'Urgent need for water supplies in Sector 7, approximately 30 families affected')"
          className="input-crisis min-h-[120px] resize-none"
          disabled={isProcessing}
        />

        <button
          onClick={analyzeInput}
          disabled={!message.trim() || isProcessing}
          className="btn-accent w-full mt-3 gap-2"
        >
          {isProcessing ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Processing...
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" />
              Process Message
            </>
          )}
        </button>

        {/* Error Display */}
        {error && (
          <div className="mt-3 p-3 bg-destructive/10 border border-destructive/20 rounded-lg text-destructive text-sm flex items-center gap-2">
            <AlertTriangle className="w-4 h-4" />
            {error}
          </div>
        )}

        {/* Extracted Data Preview */}
        {extractedData && (
          <div className="mt-4 p-4 bg-accent/10 rounded-lg border border-accent/20 animate-fade-in">
            <h4 className="text-sm font-semibold text-foreground mb-3 flex items-center justify-between">
              <span className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-accent" />
                AI Analysis
              </span>
              <span className={`text - xs px - 2 py - 0.5 rounded - full font - bold uppercase
                ${extractedData.escalationLevel === 'critical' ? 'bg-red-500/20 text-red-500' :
                  extractedData.escalationLevel === 'high' ? 'bg-orange-500/20 text-orange-500' :
                    'bg-green-500/20 text-green-500'
                } `}>
                {extractedData.escalationLevel || 'NORMAL'}
              </span>
            </h4>

            <div className="space-y-3 text-sm">

              {/* PRIMARY need & urgency */}
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="bg-background/50 p-2 rounded border border-border/50">
                  <span className="text-muted-foreground block text-[10px] uppercase">Primary Need</span>
                  <span className="font-bold text-foreground">{extractedData.need}</span>
                </div>
                <div className="bg-background/50 p-2 rounded border border-border/50">
                  <span className="text-muted-foreground block text-[10px] uppercase">Urgency</span>
                  <span className={`font - bold ${(extractedData.urgencyScore || 0) >= 7 ? 'text-destructive' : 'text-foreground'
                    } `}>
                    {((extractedData.urgencyScore || 0) * 10).toFixed(0)}/100
                  </span>
                </div>
              </div>

              {/* Why This Decision */}
              <div className="bg-background/50 p-3 rounded border border-border/50">
                <h5 className="text-xs font-semibold mb-1 flex items-center gap-1 text-muted-foreground">
                  <Brain className="w-3 h-3" /> Why This Decision
                </h5>
                <p className="text-xs text-foreground/90 leading-snug">
                  {extractedData.explanation || "No explanation provided."}
                </p>
              </div>

              {/* Location & Quantity */}
              <div className="flex justify-between text-xs px-1 text-muted-foreground">
                <span>📍 {extractedData.location} <span className="text-[10px]">({extractedData.locationConfidence}%)</span></span>
                <span>👥 {extractedData.quantityRaw ? formatPeopleCount(extractedData.quantityRaw, extractedData.quantity || 1) : 'Unknown'}</span>
              </div>

              {/* Action State */}
              <div className="mt-1">
                <div className={`w - full text - xs font - bold py - 2 rounded flex items - center justify - center gap - 2
                     ${extractedData.actionRecommendation?.toLowerCase().includes('dispatch') ? 'bg-destructive text-destructive-foreground' :
                    'bg-secondary text-secondary-foreground'
                  } `}>
                  {extractedData.actionRecommendation?.toLowerCase().includes('dispatch') ? <AlertTriangle className="w-3 h-3" /> : null}
                  {extractedData.actionRecommendation || 'MONITOR'}
                </div>
              </div>

            </div>
            <div className="flex gap-2 mt-4">
              <button onClick={confirmCase} className="btn-primary flex-1">
                <Send className="w-4 h-4 mr-2" />
                Add Case
              </button>
              <button onClick={() => setExtractedData(null)} className="btn-secondary">
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Case List */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 scrollbar-thin">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-sm font-semibold text-foreground">
            Active Cases ({cases.length})
          </h3>
        </div>

        {cases.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <AlertTriangle className="w-10 h-10 mx-auto mb-3 opacity-30" />
            <p className="text-sm">No active cases</p>
            <p className="text-xs">Process a crisis message to create one</p>
          </div>
        ) : (
          cases
            .sort((a, b) => b.urgencyScore - a.urgencyScore)
            .map((crisisCase, index) => (
              <CrisisCard
                key={crisisCase.id}
                crisisCase={{ ...crisisCase, rank: index + 1 }}
                onExplainScore={onExplainScore}
              />
            ))
        )}
      </div>
    </div>
  );
};

export default CrisisInputPanel;
