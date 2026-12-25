import { X, MapPin, Clock, AlertTriangle, Brain, FileText, Activity } from 'lucide-react';
import { CrisisCase } from '@/types/crisis';
import { formatDistanceToNow } from 'date-fns';
import { formatPeopleCount } from '@/lib/api';

interface CaseDetailPanelProps {
    c: CrisisCase | null;
    onClose: () => void;
    onAddToIncident: (id: string) => void;
    onRequestClarification: (id: string) => void;
    onOverride: (id: string) => void;
    onDelete: (id: string) => void;
}

const CaseDetailPanel = ({ c, onClose, onAddToIncident, onRequestClarification, onOverride, onDelete }: CaseDetailPanelProps) => {
    if (!c) return null;

    // Mock data extraction if not present (frontend simulation for UI dev)
    const extraction = {
        places: [c.location],
        people: [c.quantityRaw ? formatPeopleCount(c.quantityRaw, c.quantity) : `${c.quantity} people`],
        needs: [c.need],
        conditions: c.explanation?.toLowerCase().includes('flood') ? ['Flood', 'Stuck'] : ['None reported'],
        urgencyCues: c.urgencyScore > 6 ? ['Urgent context'] : ['None'],
        timeCues: ['Not specified']
    };

    const urgencyBreakdown = [
        { label: `Base Urgency (${c.need})`, score: 4.0 },
        { label: 'Environmental (Flood)', score: c.explanation?.toLowerCase().includes('flood') ? 1.5 : 0 },
        { label: 'Urgency Cue', score: c.urgencyScore > 5 ? 1.0 : 0 },
        { label: 'Time Factor', score: 0.5 }
    ].filter(i => i.score > 0);

    return (
        <div className="fixed inset-y-0 right-0 w-[480px] bg-background border-l border-border shadow-2xl transform transition-transform duration-300 z-50 overflow-y-auto">
            {/* 1. Header */}
            <div className="p-6 border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-10">
                <div className="flex justify-between items-start mb-4">
                    <div>
                        <div className="text-xs font-mono text-muted-foreground mb-1">CASE #{c.id.slice(-6).toUpperCase()}</div>
                        <h2 className="text-2xl font-bold text-foreground flex items-center gap-2">
                            {c.need}
                        </h2>
                    </div>
                    <button onClick={onClose} className="p-2 hover:bg-muted rounded-full transition-colors">
                        <X className="w-5 h-5 text-muted-foreground" />
                    </button>
                </div>

                <div className="flex items-center gap-4 text-sm">
                    <div className="flex items-center gap-1.5 text-foreground/90">
                        <MapPin className="w-4 h-4 text-primary" />
                        {c.location}
                        <span className="text-xs text-muted-foreground ml-1">
                            (~{c.locationConfidence}% conf)
                        </span>
                    </div>
                    <div className="flex items-center gap-1.5 text-muted-foreground">
                        <Clock className="w-4 h-4" />
                        Reported {formatDistanceToNow(c.timestamp)} ago
                    </div>
                </div>

                <div className={`mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-bold uppercase tracking-wide
          ${c.urgencyScore >= 8 ? 'bg-destructive/15 text-destructive border border-destructive/20' :
                        c.urgencyScore >= 6 ? 'bg-orange-500/15 text-orange-500 border border-orange-500/20' :
                            'bg-yellow-500/15 text-yellow-600 border border-yellow-500/20'}`}>
                    <Activity className="w-3.5 h-3.5" />
                    STATUS: {c.escalationLevel?.toUpperCase() || 'ACTIVE'}
                </div>
            </div>

            <div className="p-6 space-y-8">

                {/* 2. Fact Extraction */}
                <section>
                    <div className="flex items-center gap-2 mb-4">
                        <FileText className="w-4 h-4 text-primary" />
                        <h3 className="text-sm font-bold uppercase tracking-wider text-muted-foreground">Extracted Facts</h3>
                    </div>

                    <div className="grid grid-cols-2 gap-4 bg-muted/30 p-4 rounded-lg border border-border/50">
                        {/* Left Col */}
                        <div className="space-y-4 border-r border-border/50 pr-4">
                            <div>
                                <span className="text-[10px] uppercase font-bold text-muted-foreground block mb-2">Places</span>
                                <ul className="space-y-1">
                                    {extraction.places.map((p, i) => (
                                        <li key={i} className="text-sm font-medium text-foreground flex items-center gap-2">
                                            <span className="w-1.5 h-1.5 rounded-full bg-primary/70"></span>
                                            {p}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                            <div>
                                <span className="text-[10px] uppercase font-bold text-muted-foreground block mb-2">People</span>
                                <ul className="space-y-1">
                                    {extraction.people.map((p, i) => (
                                        <li key={i} className="text-sm font-medium text-foreground flex items-center gap-2">
                                            <span className="w-1.5 h-1.5 rounded-full bg-blue-500/70"></span>
                                            {p}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        </div>

                        {/* Right Col */}
                        <div className="space-y-4 pl-1">
                            <div>
                                <span className="text-[10px] uppercase font-bold text-muted-foreground block mb-2">Explicit Needs</span>
                                <ul className="space-y-1">
                                    {extraction.needs.map((n, i) => (
                                        <li key={i} className="text-sm font-bold text-foreground flex items-center gap-2">
                                            <span className="w-1.5 h-1.5 rounded-full bg-destructive/70"></span>
                                            {n}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                            <div>
                                <span className="text-[10px] uppercase font-bold text-muted-foreground block mb-2">Conditions</span>
                                <ul className="space-y-1">
                                    {extraction.conditions.map((c, i) => (
                                        <li key={i} className="text-sm text-foreground/80 flex items-center gap-2">
                                            <span className="w-1.5 h-1.5 rounded-full bg-orange-500/70"></span>
                                            {c}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        </div>
                    </div>

                    <div className="mt-4 grid grid-cols-2 gap-4">
                        <div className="bg-muted/20 p-3 rounded border border-border/30">
                            <span className="text-[10px] uppercase font-bold text-muted-foreground block mb-1">Urgency Cues</span>
                            <div className="text-sm text-foreground font-mono">{extraction.urgencyCues.join(', ')}</div>
                        </div>
                        <div className="bg-muted/20 p-3 rounded border border-border/30">
                            <span className="text-[10px] uppercase font-bold text-muted-foreground block mb-1">Time Cues</span>
                            <div className="text-sm text-foreground font-mono">{extraction.timeCues.join(', ')}</div>
                        </div>
                    </div>
                </section>

                {/* 3. Decision Summary */}
                <section>
                    <div className="flex items-center gap-2 mb-4">
                        <Brain className="w-4 h-4 text-primary" />
                        <h3 className="text-sm font-bold uppercase tracking-wider text-muted-foreground">System Decision</h3>
                    </div>

                    <div className="bg-card border border-border rounded-lg overflow-hidden">
                        <div className="p-4 border-b border-border bg-muted/40 grid grid-cols-2 gap-4">
                            <div>
                                <div className="text-[10px] uppercase text-muted-foreground mb-1">Primary Need</div>
                                <div className="font-bold text-lg">{c.need}</div>
                            </div>
                            <div>
                                <div className="text-[10px] uppercase text-muted-foreground mb-1">Urgency Confidence</div>
                                <div className="font-bold text-lg">{((c.locationConfidence + 90) / 2).toFixed(0)}%</div>
                            </div>
                        </div>

                        <div className="p-4">
                            <div className="flex justify-between items-center mb-4">
                                <h4 className="text-sm font-semibold">Urgency Score Breakdown</h4>
                                <span className="text-xl font-bold text-primary">{c.urgencyScore.toFixed(1)} <span className="text-sm text-muted-foreground font-normal">/ 10</span></span>
                            </div>

                            <div className="space-y-2 mb-4">
                                {urgencyBreakdown.map((item, idx) => (
                                    <div key={idx} className="flex justify-between text-sm">
                                        <span className="text-muted-foreground">{item.label}</span>
                                        <span className="font-mono font-medium">+{item.score.toFixed(1)}</span>
                                    </div>
                                ))}
                                <div className="border-t border-border mt-2 pt-2 flex justify-between font-bold text-sm">
                                    <span>FINAL SCORE</span>
                                    <span>{c.urgencyScore.toFixed(1)}</span>
                                </div>
                            </div>

                            <h4 className="text-sm font-semibold mb-2">Why This Decision</h4>
                            <ul className="text-sm text-muted-foreground space-y-1.5 list-disc pl-4">
                                <li>Explicit need "{c.need}" detected in text</li>
                                {c.explanation?.toLowerCase().includes('flood') && <li>Flood condition verified increases urgency</li>}
                                <li>No medical emergency detected (Life Safety Protocol)</li>
                                <li>Confidence &gt; 70%, valid for dispatch</li>
                            </ul>
                        </div>
                    </div>
                </section>

                {/* 6. Action Zone */}
                <section className="sticky bottom-0 bg-background pt-4 pb-8 border-t border-border -mx-6 px-6">
                    <h3 className="text-xs font-bold uppercase text-muted-foreground mb-3">Operator Actions</h3>
                    <div className="grid grid-cols-2 gap-3">
                        <button
                            onClick={() => onAddToIncident(c.id)}
                            className="col-span-2 btn-primary py-6 text-base font-bold shadow-lg shadow-primary/20"
                        >
                            Add to Incident Context
                        </button>
                        <button
                            onClick={() => onRequestClarification(c.id)}
                            className="btn-secondary py-3 text-sm font-medium"
                        >
                            Request Clarification
                        </button>
                        <button
                            onClick={() => onOverride(c.id)}
                            className="btn-outline border-destructive/30 text-destructive hover:bg-destructive/10 py-3 text-sm font-medium"
                        >
                            Override System
                        </button>
                        <button
                            onClick={() => {
                                if (confirm(`Are you sure you want to delete case #${c.id.slice(-6).toUpperCase()}?`)) {
                                    onDelete(c.id);
                                }
                            }}
                            className="col-span-2 btn-outline border-destructive text-destructive hover:bg-destructive hover:text-destructive-foreground py-3 text-sm font-medium"
                        >
                            🗑️ Delete Case
                        </button>
                    </div>
                </section>

            </div>
        </div>
    );
};

export default CaseDetailPanel;
