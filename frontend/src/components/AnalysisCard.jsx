import React from 'react';
import { AlertCircle, MapPin, Package, Siren, Truck, Phone, Clock, BrainCircuit } from 'lucide-react';
import clsx from 'clsx';

const AnalysisCard = ({ result }) => {
    if (!result || !result.extraction) return null;

    const { extraction, grasp_step1, volatility, multi_agent } = result;

    const urgencyColor =
        volatility.final_urgency >= 90 ? 'bg-red-950/50 border-red-500 text-red-200' :
            volatility.final_urgency >= 70 ? 'bg-orange-950/50 border-orange-500 text-orange-200' :
                'bg-slate-800/50 border-slate-600 text-slate-300';

    return (
        <div className="w-full mt-2 space-y-2">
            <div className={clsx("p-3 rounded-lg border", urgencyColor)}>
                <div className="flex items-center justify-between mb-2">
                    <div className="flex flex-col">
                        <span className="text-xs font-bold uppercase tracking-wider flex items-center gap-1">
                            <Siren className="w-3 h-3" />
                            Urgency: {multi_agent?.urgency || volatility.final_urgency}/100
                        </span>
                        {multi_agent?.urgency_breakdown && (
                            <div className="text-[9px] opacity-60 flex gap-2 mt-0.5">
                                <span>Sev: {multi_agent.urgency_breakdown.severity || 0}</span>
                                <span>Trn: {multi_agent.urgency_breakdown.trend || 0}</span>
                                <span>Vul: {multi_agent.urgency_breakdown.vulnerability || 0}</span>
                                <span>Ctx: {multi_agent.urgency_breakdown.context || 0}</span>
                            </div>
                        )}
                    </div>
                    <span className="text-xs opacity-75">{volatility.escalation_level}</span>
                </div>

                {volatility.volatility_boost > 0 && (
                    <div className="text-xs mb-2 bg-black/20 p-1 rounded">
                        ⚡ Boosted: {volatility.reason}
                    </div>
                )}

                <div className="grid grid-cols-3 gap-2 text-sm">
                    <div className="flex flex-col">
                        <span className="text-xs opacity-50 flex items-center gap-1"><Package className="w-3 h-3" /> Need</span>
                        <span className="font-medium">{multi_agent?.need || extraction.need}</span>
                        {multi_agent?.secondary_needs && multi_agent.secondary_needs.length > 0 && (
                            <div className="flex flex-wrap gap-1 mt-1">
                                {multi_agent.secondary_needs.map((sn, i) => (
                                    <span key={i} className="text-[9px] bg-white/10 px-1 rounded">{sn}</span>
                                ))}
                            </div>
                        )}
                        <span className="text-[10px] opacity-70 italic">{extraction.need_reasoning}</span>
                    </div>
                    <div className="flex flex-col">
                        <span className="text-xs opacity-50 flex items-center gap-1"><MapPin className="w-3 h-3" /> Location</span>
                        <span className="font-medium">{multi_agent?.location || extraction.location}</span>
                    </div>
                    <div className="flex flex-col">
                        <span className="text-xs opacity-50 flex items-center gap-1"><AlertCircle className="w-3 h-3" /> Quantity</span>
                        <span className="font-medium">{multi_agent?.quantity || extraction.quantity || 'Unknown'}</span>
                    </div>
                </div>

                {/* News & Weather Context (Real-Time) */}
                {multi_agent?.raw_news && (
                    <div className="mt-3 pt-2 border-t border-white/10">
                        <div className="text-[10px] text-blue-400 font-bold uppercase tracking-wider mb-2 flex items-center gap-1">
                            <Siren className="w-3 h-3" /> Real-Time Context
                        </div>
                        <div className="bg-blue-950/30 border border-blue-500/30 rounded p-2 text-xs space-y-1">
                            {multi_agent.raw_news.is_active_emergency_zone && (
                                <div className="text-red-300 font-bold flex items-center gap-1">
                                    ⚠️ Active Emergency Zone Confirmed
                                </div>
                            )}
                            <div className="text-blue-300">
                                {multi_agent.raw_news.weather_context}
                            </div>
                            {multi_agent.raw_news.recommendation && (
                                <div className="text-blue-200/70 italic mt-1">
                                    "{multi_agent.raw_news.recommendation}"
                                </div>
                            )}
                        </div>
                    </div>
                )}

                {/* POI Analysis (Temple Predictions) */}
                {multi_agent?.raw_poi && multi_agent.raw_poi.predictions && multi_agent.raw_poi.predictions.length > 0 && (
                    <div className="mt-3 pt-2 border-t border-white/10">
                        <div className="text-[10px] text-purple-400 font-bold uppercase tracking-wider mb-2 flex items-center gap-1">
                            <MapPin className="w-3 h-3" /> Potential Locations (POI)
                        </div>
                        <div className="space-y-2">
                            {multi_agent.raw_poi.predictions.slice(0, 3).map((poi, i) => (
                                <div key={i} className="bg-purple-950/30 border border-purple-500/30 rounded p-2">
                                    <div className="flex justify-between items-start">
                                        <div className="font-medium text-purple-200 text-xs">{poi.poi_name}</div>
                                        <div className="text-[10px] bg-purple-500/20 px-1 rounded text-purple-300">
                                            {Math.round(poi.confidence * 100)}%
                                        </div>
                                    </div>
                                    <div className="text-[10px] text-purple-300/60 mt-1">
                                        {poi.reason}
                                    </div>
                                    <div className="flex gap-2 mt-1">
                                        {poi.has_water_body && (
                                            <span className="text-[9px] bg-blue-500/20 text-blue-300 px-1 rounded">Water Body</span>
                                        )}
                                        {poi.population_density === 'high' && (
                                            <span className="text-[9px] bg-red-500/20 text-red-300 px-1 rounded">High Density</span>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Resource Matching Section */}
                {multi_agent?.matched_resources && multi_agent.matched_resources.length > 0 && (
                    <div className="mt-3 pt-2 border-t border-white/10">
                        <div className="text-[10px] text-emerald-400 font-bold uppercase tracking-wider mb-2 flex items-center gap-1">
                            <Truck className="w-3 h-3" /> Resources Matched
                        </div>
                        <div className="bg-emerald-950/30 border border-emerald-500/30 rounded p-2 space-y-2">
                            {multi_agent.matched_resources.slice(0, 2).map((resource, i) => (
                                <div key={i} className="flex justify-between items-center text-xs">
                                    <div>
                                        <div className="font-medium text-emerald-300">{resource.name}</div>
                                        <div className="text-emerald-400/70 flex items-center gap-2">
                                            <span className="flex items-center gap-1">
                                                <MapPin className="w-2 h-2" /> {resource.distance_km}km
                                            </span>
                                            <span className="flex items-center gap-1">
                                                <Clock className="w-2 h-2" /> ETA {resource.eta_minutes}min
                                            </span>
                                        </div>
                                    </div>
                                    <div className="text-right">
                                        <div className="text-emerald-400 flex items-center gap-1">
                                            <Phone className="w-2 h-2" />
                                        </div>
                                        <div className="text-[10px] text-emerald-300/60">{resource.contact}</div>
                                    </div>
                                </div>
                            ))}
                        </div>
                        {multi_agent.assignment_recommendations && multi_agent.assignment_recommendations.length > 0 && (
                            <div className="mt-2 text-[10px] text-emerald-400">
                                {multi_agent.assignment_recommendations[0]}
                            </div>
                        )}
                    </div>
                )}

                {/* Decision Logic Section */}
                {(multi_agent?.escalation_reason || multi_agent?.raw_decision?.reasoning) && (
                    <div className="mt-3 pt-2 border-t border-white/10">
                        <div className="text-[10px] text-white/50 mb-1 font-bold uppercase tracking-wider flex items-center gap-1">
                            <BrainCircuit className="w-3 h-3" /> Decision Logic
                        </div>
                        <div className="bg-slate-900/40 border border-white/10 rounded p-2 text-xs space-y-2">
                            {multi_agent.escalation_reason && (
                                <div className="text-yellow-200">
                                    <span className="opacity-50">Escalation:</span> {multi_agent.escalation_reason}
                                </div>
                            )}
                            {multi_agent.raw_decision?.reasoning && multi_agent.raw_decision.reasoning !== multi_agent.escalation_reason && (
                                <div className="text-slate-300 italic">
                                    "{multi_agent.raw_decision.reasoning}"
                                </div>
                            )}
                        </div>
                    </div>
                )}

                {/* GRASP Logic visibility */}
                <div className="mt-3 pt-2 border-t border-white/10">
                    <div className="text-[10px] text-white/50 mb-1">GRASP INTELLIGENCE</div>
                    {grasp_step1.entities.slice(0, 4).map((e, i) => (
                        <div key={i} className="flex justify-between text-xs">
                            <span>{e.type}: <b>{e.value}</b></span>
                            <span className={e.confidence < 0.7 ? "text-yellow-400" : "text-green-400"}>
                                {Math.round(e.confidence * 100)}%
                            </span>
                        </div>
                    ))}
                    {grasp_step1.escalation_required && (
                        <div className="mt-1 text-xs text-yellow-400">
                            ⚠️ Escalation Triggered: {grasp_step1.summary_reason}
                        </div>
                    )}
                </div>

                {/* Agent Traces (collapsible) */}
                {multi_agent?.agent_traces && (
                    <details className="mt-2">
                        <summary className="text-[10px] text-slate-500 cursor-pointer hover:text-slate-400">
                            View Agent Pipeline ({multi_agent.agent_traces.length} agents)
                        </summary>
                        <div className="mt-1 text-[10px] space-y-1">
                            {multi_agent.agent_traces.map((trace, i) => (
                                <div key={i} className="flex items-center gap-2">
                                    <span className={trace.error ? "text-red-400" : "text-green-400"}>
                                        {trace.error ? "✗" : "✓"}
                                    </span>
                                    <span className="text-slate-400">{trace.agent_name}:</span>
                                    <span className="text-slate-500">{trace.output_summary}</span>
                                </div>
                            ))}
                        </div>
                    </details>
                )}
            </div>
        </div>
    );
};

export default AnalysisCard;
