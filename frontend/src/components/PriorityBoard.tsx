// ResQSense Priority Board Component
// Displays Fast Lane + Location Clusters with severity ranking

import { useState, useEffect } from 'react';
import { AlertTriangle, Zap, MapPin, TrendingUp, Users, Clock, ChevronRight, RefreshCw } from 'lucide-react';
import { LocationCluster, FastLaneCase, PriorityBoard, buildPriorityBoard, getSeverityLevel } from '@/lib/clustering';

interface PriorityBoardProps {
    onSelectCluster?: (cluster: LocationCluster) => void;
    onSelectFastLane?: (fastLane: FastLaneCase) => void;
}

const PriorityBoardComponent = ({ onSelectCluster, onSelectFastLane }: PriorityBoardProps) => {
    const [priorityBoard, setPriorityBoard] = useState<PriorityBoard | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedClusterId, setSelectedClusterId] = useState<string | null>(null);

    const fetchPriorityBoard = async () => {
        setLoading(true);
        try {
            const board = await buildPriorityBoard();
            setPriorityBoard(board);
            setError(null);
        } catch (err) {
            console.error('Failed to build priority board:', err);
            setError('Connection Error: Failed to fetch live data from Supabase. Please check your network or configuration.');
            setPriorityBoard(null);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchPriorityBoard();
        // Refresh every 30 seconds
        const interval = setInterval(fetchPriorityBoard, 30000);
        return () => clearInterval(interval);
    }, []);

    const getSeverityStyles = (score: number) => {
        const level = getSeverityLevel(score);
        switch (level) {
            case 'critical':
                return 'bg-destructive/10 border-destructive/30 text-destructive';
            case 'high':
                return 'bg-orange-500/10 border-orange-500/30 text-orange-600';
            case 'medium':
                return 'bg-yellow-500/10 border-yellow-500/30 text-yellow-600';
            default:
                return 'bg-green-500/10 border-green-500/30 text-green-600';
        }
    };

    const getSeverityDot = (score: number) => {
        const level = getSeverityLevel(score);
        switch (level) {
            case 'critical': return 'bg-destructive';
            case 'high': return 'bg-orange-500';
            case 'medium': return 'bg-yellow-500';
            default: return 'bg-green-500';
        }
    };

    if (loading) {
        return (
            <div className="h-full flex items-center justify-center">
                <RefreshCw className="w-6 h-6 animate-spin text-accent" />
            </div>
        );
    }

    if (error || !priorityBoard) {
        return (
            <div className="h-full flex items-center justify-center text-muted-foreground">
                <p>{error || 'No data'}</p>
            </div>
        );
    }

    return (
        <div className="h-full flex flex-col bg-card border-l border-border overflow-hidden">
            {/* Header */}
            <div className="p-4 border-b border-border">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-foreground flex items-center gap-2">
                        <TrendingUp className="w-5 h-5 text-accent" />
                        Priority Incidents
                    </h2>
                    <button
                        onClick={fetchPriorityBoard}
                        className="p-2 rounded-lg hover:bg-muted transition-colors"
                        title="Refresh"
                    >
                        <RefreshCw className="w-4 h-4 text-muted-foreground" />
                    </button>
                </div>
                <p className="text-sm text-muted-foreground mt-1">
                    {priorityBoard.total_active_cases} active cases
                </p>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-thin">
                {/* Fast Lane Section */}
                {priorityBoard.fast_lane.length > 0 && (
                    <div className="space-y-2">
                        <div className="flex items-center gap-2 text-destructive">
                            <Zap className="w-4 h-4" />
                            <span className="text-xs font-semibold uppercase tracking-wider">
                                Fast Lane - Immediate Action
                            </span>
                        </div>

                        {priorityBoard.fast_lane.map((fastCase) => (
                            <div
                                key={fastCase.id}
                                onClick={() => onSelectFastLane?.(fastCase)}
                                className="p-3 rounded-lg border-2 border-destructive/50 bg-destructive/5 cursor-pointer hover:bg-destructive/10 transition-all animate-pulse-slow"
                            >
                                <div className="flex items-start justify-between">
                                    <div className="flex items-center gap-2">
                                        <AlertTriangle className="w-5 h-5 text-destructive" />
                                        <div>
                                            <p className="font-semibold text-destructive">{fastCase.location}</p>
                                            <p className="text-sm text-foreground">{fastCase.need}</p>
                                        </div>
                                    </div>
                                    <span className="text-xs font-bold text-destructive bg-destructive/20 px-2 py-1 rounded">
                                        {fastCase.urgency_score}
                                    </span>
                                </div>
                                <p className="text-xs text-destructive/70 mt-2 flex items-center gap-1">
                                    <Clock className="w-3 h-3" />
                                    {fastCase.reason}
                                </p>
                            </div>
                        ))}
                    </div>
                )}

                {/* Incident Clusters Section */}
                <div className="space-y-2">
                    <div className="flex items-center gap-2 text-muted-foreground">
                        <MapPin className="w-4 h-4" />
                        <span className="text-xs font-semibold uppercase tracking-wider">
                            Incident Clusters
                        </span>
                    </div>

                    {priorityBoard.clusters.length === 0 ? (
                        <div className="text-center py-8 text-muted-foreground">
                            <MapPin className="w-8 h-8 mx-auto mb-2 opacity-30" />
                            <p className="text-sm">No active clusters</p>
                        </div>
                    ) : (
                        priorityBoard.clusters.map((cluster, index) => (
                            <div
                                key={cluster.cluster_id}
                                onClick={() => {
                                    setSelectedClusterId(cluster.cluster_id);
                                    onSelectCluster?.(cluster);
                                }}
                                className={`p-3 rounded-lg border cursor-pointer transition-all hover:shadow-md ${selectedClusterId === cluster.cluster_id
                                    ? 'ring-2 ring-accent'
                                    : ''
                                    } ${getSeverityStyles(cluster.severity_score)}`}
                            >
                                <div className="flex items-start justify-between">
                                    <div className="flex items-center gap-3">
                                        <div className="flex items-center justify-center w-6 h-6 rounded-full bg-foreground/10 text-xs font-bold">
                                            {index + 1}
                                        </div>
                                        <div>
                                            <p className="font-semibold text-foreground flex items-center gap-2">
                                                <span className={`w-2 h-2 rounded-full ${getSeverityDot(cluster.severity_score)}`} />
                                                {cluster.location}
                                            </p>
                                            <p className="text-sm text-muted-foreground">
                                                {cluster.dominant_need} • {cluster.report_count} reports
                                            </p>
                                        </div>
                                    </div>
                                    <div className="text-right">
                                        <span className="text-lg font-bold">{cluster.severity_score}</span>
                                        <ChevronRight className="w-4 h-4 inline-block ml-1 opacity-50" />
                                    </div>
                                </div>

                                {/* Expanded details when selected */}
                                {selectedClusterId === cluster.cluster_id && (
                                    <div className="mt-3 pt-3 border-t border-current/20 space-y-2 animate-fade-in">
                                        <div className="grid grid-cols-2 gap-2 text-xs">
                                            <div>
                                                <span className="text-muted-foreground">Max Urgency:</span>
                                                <span className="ml-1 font-semibold">{cluster.max_urgency}</span>
                                            </div>
                                            <div>
                                                <span className="text-muted-foreground">Avg Urgency:</span>
                                                <span className="ml-1 font-semibold">{cluster.avg_urgency}</span>
                                            </div>
                                            <div>
                                                <span className="text-muted-foreground">Critical:</span>
                                                <span className="ml-1 font-semibold">{cluster.critical_cases}</span>
                                            </div>
                                            <div>
                                                <span className="text-muted-foreground">Trend:</span>
                                                <span className="ml-1 font-semibold capitalize">{cluster.trend}</span>
                                            </div>
                                        </div>

                                        {/* Needs breakdown */}
                                        <div className="flex flex-wrap gap-1">
                                            {Object.entries(cluster.needs_breakdown).map(([need, count]) => (
                                                <span
                                                    key={need}
                                                    className="text-xs px-2 py-0.5 rounded-full bg-foreground/10"
                                                >
                                                    {need} ({count})
                                                </span>
                                            ))}
                                        </div>
                                    </div>
                                )}
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* Footer */}
            <div className="p-3 border-t border-border text-xs text-muted-foreground text-center">
                Updated: {priorityBoard.last_computed.toLocaleTimeString()}
            </div>
        </div>
    );
};

export default PriorityBoardComponent;
