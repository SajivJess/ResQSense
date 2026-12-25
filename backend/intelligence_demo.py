"""
Intelligence Layer Demonstration
Showcases the three innovative modules independently and integrated.
"""

from datetime import datetime, timedelta
from urgency_volatility import UrgencyVolatilityEngine
from silent_area_monitor import SilentAreaMonitor
from dispatcher_load_manager import DispatcherLoadManager


def demo_urgency_volatility():
    """Demonstrate urgency volatility detection."""
    print("\n" + "=" * 80)
    print("INNOVATION 1: URGENCY VOLATILITY DETECTION")
    print("Time-Based Escalation Engine")
    print("=" * 80)
    
    engine = UrgencyVolatilityEngine()
    base_time = datetime.now()
    
    print("\n📌 SCENARIO: Same person sending repeated distress from same location")
    print("─" * 80)
    
    # Message 1: Initial report (T+0)
    print("\n[T+0 min] Initial message:")
    print('  "Need water in Tambaram area"')
    
    result1 = engine.analyze_volatility(
        message_text="Need water in Tambaram area",
        base_urgency=45.0,
        location="Tambaram",
        sender_id="person_001",
        entities={'needs': ['water']},
        timestamp=base_time
    )
    
    print(f"\n  Base Urgency: {result1.base_urgency:.0f}")
    print(f"  Volatility Boost: +{result1.volatility_boost:.0f}")
    print(f"  Final Urgency: {result1.final_urgency:.0f}")
    print(f"  Escalation Level: {result1.escalation_level.upper()}")
    print(f"  Reason: {result1.reason}")
    
    # Message 2: Repeated after 15 minutes (T+15)
    print("\n[T+15 min] Second message from same person/area:")
    print('  "Still need water in Tambaram, situation getting worse"')
    
    result2 = engine.analyze_volatility(
        message_text="Still need water in Tambaram, situation getting worse",
        base_urgency=50.0,
        location="Tambaram",
        sender_id="person_001",
        entities={'needs': ['water']},
        timestamp=base_time + timedelta(minutes=15)
    )
    
    print(f"\n  Base Urgency: {result2.base_urgency:.0f}")
    print(f"  Volatility Boost: +{result2.volatility_boost:.0f} ⬆️")
    print(f"  Final Urgency: {result2.final_urgency:.0f}")
    print(f"  Escalation Level: {result2.escalation_level.upper()}")
    print(f"  Reason: {result2.reason}")
    if result2.contributing_factors:
        print(f"  Factors:")
        for factor in result2.contributing_factors:
            print(f"    • {factor}")
    
    # Message 3: Critical escalation after 35 minutes (T+35)
    print("\n[T+35 min] Third message - severity increased:")
    print('  "URGENT: Desperate for water in Tambaram, children suffering"')
    
    result3 = engine.analyze_volatility(
        message_text="URGENT: Desperate for water in Tambaram, children suffering",
        base_urgency=55.0,
        location="Tambaram",
        sender_id="person_001",
        entities={'needs': ['water']},
        timestamp=base_time + timedelta(minutes=35)
    )
    
    print(f"\n  Base Urgency: {result3.base_urgency:.0f}")
    print(f"  Volatility Boost: +{result3.volatility_boost:.0f} ⬆️⬆️")
    print(f"  Final Urgency: {result3.final_urgency:.0f}")
    print(f"  Escalation Level: {result3.escalation_level.upper()}")
    print(f"  Reason: {result3.reason}")
    if result3.contributing_factors:
        print(f"  Factors:")
        for factor in result3.contributing_factors:
            print(f"    • {factor}")
    
    print("\n✅ KEY INSIGHT:")
    print("   Same message text gets escalated due to:")
    print("   • Repeated sender pattern")
    print("   • Same location over time")
    print("   • Increasing severity keywords")
    print("   • Unresolved duration")
    print(f"\n   💡 Urgency increased from {result1.base_urgency:.0f} → {result3.final_urgency:.0f} "
          f"(+{result3.final_urgency - result1.base_urgency:.0f} boost)")


def demo_silent_area_monitor():
    """Demonstrate silent area detection."""
    print("\n\n" + "=" * 80)
    print("INNOVATION 2: SILENT AREA MONITOR")
    print("Negative Signal Awareness - Detecting Dangerous Silence")
    print("=" * 80)
    
    monitor = SilentAreaMonitor()
    base_time = datetime.now()
    
    # Set hazard contexts
    monitor.set_hazard_context("Saidapet", "Heavy rainfall and flooding")
    monitor.set_hazard_context("Tambaram", "Moderate flooding")
    monitor.set_hazard_context("Pallavaram", "Severe flood warning")
    
    print("\n📌 SCENARIO: Analyzing message patterns across different areas")
    print("─" * 80)
    
    # Simulate messages from different areas
    print("\n[T+0 to T+60 min] Recording incoming messages:")
    
    # Tambaram: Good activity (5 messages)
    for i in range(5):
        monitor.record_message("Tambaram", base_time + timedelta(minutes=i*10))
    print("  • Tambaram: 5 messages received (good activity)")
    
    # Saidapet: Moderate activity (2 messages)
    for i in range(2):
        monitor.record_message("Saidapet", base_time + timedelta(minutes=i*20))
    print("  • Saidapet: 2 messages received (lower than expected)")
    
    # Pallavaram: NO messages (silent - suspicious!)
    print("  • Pallavaram: 0 messages received (HIGH RISK AREA!)")
    
    # Analyze all areas
    print("\n🔍 SILENT AREA ANALYSIS:")
    print("─" * 80)
    
    results = monitor.analyze_all_areas(base_time + timedelta(minutes=60))
    
    for result in results:
        if result.silence_score >= 20:  # Only show concerning areas
            status_emoji = {
                'critical': '🔴',
                'high': '🟠',
                'medium': '🟡',
                'low': '🟢'
            }.get(result.risk_level, '⚪')
            
            print(f"\n{status_emoji} {result.area.upper()}")
            print(f"   Status: {result.status}")
            print(f"   Silence Score: {result.silence_score:.0f}/100")
            print(f"   Hazard Context: {result.hazard_context}")
            print(f"   Expected Reports: {result.expected_reports:.1f}")
            print(f"   Actual Reports: {result.actual_reports}")
            print(f"   Report Density: {result.report_density}")
            print(f"   ⚡ Action: {result.recommended_action}")
            
            if result.contributing_factors:
                print(f"   Factors:")
                for factor in result.contributing_factors:
                    print(f"     • {factor}")
    
    print("\n✅ KEY INSIGHT:")
    print("   Silence doesn't mean safe!")
    print("   • High-risk areas with zero messages flagged for verification")
    print("   • Prevents 'loud areas only' resource allocation bias")
    print("   • Could indicate communication breakdown or infrastructure failure")


def demo_dispatcher_load_manager():
    """Demonstrate dispatcher load management."""
    print("\n\n" + "=" * 80)
    print("INNOVATION 3: DISPATCHER LOAD MANAGER")
    print("Decision Friction Scoring - Protecting Human Performance")
    print("=" * 80)
    
    manager = DispatcherLoadManager(
        max_concurrent_critical=3,
        max_concurrent_high=8
    )
    base_time = datetime.now()
    
    print("\n📌 SCENARIO: Flood of incoming alerts overwhelming dispatcher")
    print("─" * 80)
    
    # Simulate 15 incoming alerts with clustering patterns
    alerts_data = [
        ("Family needs water in Tambaram School area", 85, "Tambaram", ["water"]),
        ("Urgent water needed near Tambaram School", 87, "Tambaram", ["water"]),
        ("5 families without water in Tambaram", 82, "Tambaram", ["water"]),
        ("Medical emergency at Saidapet Hospital", 95, "Saidapet", ["medical"]),
        ("Doctor needed urgently in Saidapet", 93, "Saidapet", ["medical"]),
        ("Trapped people need rescue in Velachery", 90, "Velachery", ["rescue"]),
        ("Food shortage in Adyar area", 60, "Adyar", ["food"]),
        ("Need shelter in Kodambakkam", 55, "Kodambakkam", ["shelter"]),
        ("Rescue needed in Velachery bridge area", 88, "Velachery", ["rescue"]),
        ("More families need water in Tambaram", 84, "Tambaram", ["water"]),
        ("Power outage in Anna Nagar", 40, "Anna Nagar", ["power"]),
        ("Transport needed in Chromepet", 50, "Chromepet", ["transport"]),
        ("Medical supplies needed at Saidapet", 92, "Saidapet", ["medical"]),
        ("Urgent rescue in Velachery", 89, "Velachery", ["rescue"]),
        ("Critical water shortage Tambaram School", 86, "Tambaram", ["water"]),
    ]
    
    print(f"\n[T+0 to T+30 min] {len(alerts_data)} alerts incoming:")
    
    for i, (msg, urgency, loc, needs) in enumerate(alerts_data):
        timestamp = base_time + timedelta(minutes=i*2)
        alert = manager.add_alert(msg, urgency, loc, needs, timestamp)
        print(f"  {i+1}. [{loc}] {msg[:50]}... (Urgency: {urgency})")
    
    # Get display recommendations
    print("\n🎯 LOAD MANAGEMENT ANALYSIS:")
    print("─" * 80)
    
    recommendations = manager.get_display_recommendations()
    
    print(f"\n📊 ALERT MANAGEMENT:")
    print(f"   Total Alerts Received: {len(alerts_data)}")
    print(f"   Alerts to Display: {recommendations.displayed_as}")
    print(f"   Alerts Merged/Suppressed: {recommendations.total_suppressed}")
    print(f"   Clusters Created: {recommendations.alerts_merged}")
    
    load_emoji = "🔴" if recommendations.cognitive_load_score >= 80 else \
                 "🟡" if recommendations.cognitive_load_score >= 60 else "🟢"
    print(f"\n{load_emoji} Cognitive Load Score: {recommendations.cognitive_load_score:.1f}/100")
    print(f"   Status: {recommendations.reason}")
    print(f"   Recommendation: {recommendations.recommended_action}")
    
    print(f"\n📦 ALERT CLUSTERS (Displayed to Dispatcher):")
    print("─" * 80)
    
    for i, cluster in enumerate(recommendations.cluster_details, 1):
        print(f"\n   Cluster {i}: {cluster['location_group']} - {cluster['need_type']}")
        print(f"     Urgency: {cluster['urgency']:.0f}")
        print(f"     Alerts Merged: {cluster['alerts_merged']}")
        print(f"     Time Span: {cluster['time_span_minutes']} minutes")
    
    # Get high priority summary
    print("\n🚨 HIGH-PRIORITY SUMMARY FOR DISPATCHER:")
    print("─" * 80)
    
    summary = manager.get_high_priority_summary()
    print(f"   Critical Alerts: {summary['critical_alerts']}")
    print(f"   High Priority Alerts: {summary['high_priority_alerts']}")
    print(f"   Estimated People Affected: {summary['total_people_affected']}")
    
    if summary['critical_details']:
        print(f"\n   🔴 CRITICAL INCIDENTS (Top Priority):")
        for detail in summary['critical_details']:
            print(f"     • {detail['location']} - {detail['need']} (Urgency: {detail['urgency']:.0f})")
    
    print("\n✅ KEY INSIGHT:")
    print("   Similar alerts clustered to prevent decision paralysis")
    print("   • 15 alerts → 5-6 actionable clusters")
    print("   • Cognitive load monitored in real-time")
    print("   • Dispatcher sees organized, prioritized information")
    print("   • Prevents alert fatigue and missed critical incidents")


def demo_integrated_pipeline():
    """Demonstrate all three working together."""
    print("\n\n" + "=" * 80)
    print("INTEGRATED INTELLIGENCE LAYER")
    print("All Three Innovations Working Together")
    print("=" * 80)
    
    # Initialize all components
    volatility = UrgencyVolatilityEngine()
    monitor = SilentAreaMonitor()
    manager = DispatcherLoadManager()
    
    base_time = datetime.now()
    
    print("\n📌 REAL-WORLD SCENARIO: 2-Hour Flood Emergency")
    print("─" * 80)
    
    # Set hazard contexts
    monitor.set_hazard_context("Tambaram", "Flash flood warning")
    monitor.set_hazard_context("Saidapet", "Severe flooding")
    monitor.set_hazard_context("Pallavaram", "Critical flood zone")
    
    # Simulate realistic message flow
    messages = [
        # Hour 1: Initial reports
        (0, "Need help in Tambaram", 45, "Tambaram", "sender_001", ["rescue"]),
        (5, "Water needed in Saidapet", 50, "Saidapet", "sender_002", ["water"]),
        (10, "Medical emergency Saidapet", 80, "Saidapet", "sender_003", ["medical"]),
        
        # Hour 1: Repeated distress (should escalate)
        (20, "Still stuck in Tambaram, water rising", 50, "Tambaram", "sender_001", ["rescue"]),
        (25, "Desperate for water in Saidapet", 55, "Saidapet", "sender_002", ["water"]),
        
        # Hour 1: More reports from active areas
        (30, "Family trapped in Tambaram", 70, "Tambaram", "sender_004", ["rescue"]),
        (35, "Rescue needed in Saidapet", 75, "Saidapet", "sender_005", ["rescue"]),
        
        # Hour 2: Critical escalation
        (65, "CRITICAL: Tambaram situation dire", 60, "Tambaram", "sender_001", ["rescue"]),
        (70, "Children in danger Saidapet", 85, "Saidapet", "sender_002", ["rescue"]),
        
        # Note: Pallavaram has ZERO reports (silent area - should be flagged!)
    ]
    
    print("\n⏱️ PROCESSING MESSAGES OVER TIME:")
    print("─" * 80)
    
    for minutes, msg, base_urg, loc, sender, needs in messages:
        timestamp = base_time + timedelta(minutes=minutes)
        
        # 1. Volatility analysis
        vol_result = volatility.analyze_volatility(
            message_text=msg,
            base_urgency=base_urg,
            location=loc,
            sender_id=sender,
            entities={'needs': needs},
            timestamp=timestamp
        )
        
        # 2. Record for area monitoring
        monitor.record_message(loc, timestamp, msg)
        
        # 3. Add to load manager
        manager.add_alert(msg, vol_result.final_urgency, loc, needs, timestamp)
        
        escalation = f"(+{vol_result.volatility_boost:.0f})" if vol_result.volatility_boost > 0 else ""
        print(f"[T+{minutes:3d}min] {loc:12s} | Base: {base_urg:2.0f} → Final: {vol_result.final_urgency:2.0f} {escalation}")
    
    print("\n\n🔍 FINAL SITUATION INTELLIGENCE:")
    print("=" * 80)
    
    # Silent area analysis
    print("\n1️⃣ SILENT AREA DETECTION:")
    silent_results = monitor.analyze_all_areas(base_time + timedelta(minutes=120))
    critical_silent = [r for r in silent_results if r.status == "Silent Risk Zone"]
    
    if critical_silent:
        for result in critical_silent:
            print(f"   🔴 {result.area}: {result.status} (Score: {result.silence_score:.0f})")
            print(f"      → {result.recommended_action}")
    else:
        print("   ✓ No critical silent zones")
    
    # Dispatcher load
    print("\n2️⃣ DISPATCHER LOAD STATUS:")
    load_rec = manager.get_display_recommendations()
    print(f"   Cognitive Load: {load_rec.cognitive_load_score:.0f}/100")
    print(f"   Alerts: {len(messages)} received → {load_rec.displayed_as} displayed")
    print(f"   Clusters: {load_rec.alerts_merged} intelligent groupings")
    print(f"   Action: {load_rec.recommended_action}")
    
    # Active situations
    print("\n3️⃣ VOLATILITY TRACKING:")
    active = volatility.get_active_situations()
    print(f"   Active Unresolved: {len(active)} situations")
    for sit in active[:3]:
        print(f"   • {sit['location']}: {sit['unresolved_duration_minutes']}min unresolved (Urgency: {sit['base_urgency']:.0f})")
    
    print("\n\n" + "=" * 80)
    print("🏆 WHAT THIS ACHIEVES")
    print("=" * 80)
    print("""
    1. TEMPORAL AWARENESS
       → Messages escalate based on time and repetition
       → Not just "loud" messages, but persistent ones
    
    2. SILENCE DETECTION
       → High-risk areas with zero reports flagged
       → Prevents resource allocation bias
       → Could indicate communication breakdown
    
    3. COGNITIVE PROTECTION
       → Similar alerts merged to prevent overwhelm
       → Dispatcher sees organized, actionable intelligence
       → Real-time load monitoring
    
    💡 This is SITUATION-LEVEL INTELLIGENCE, not just entity extraction.
    💡 You're reasoning about patterns, gaps, and human capacity.
    💡 This is what separates a demo from a production system.
    """)


def main():
    """Run all demonstrations."""
    print("\n" + "🔷" * 40)
    print(" " * 20 + "INTELLIGENCE LAYER SHOWCASE")
    print(" " * 15 + "Three Breakthrough Innovations for GRASP")
    print("🔷" * 40)
    
    # Individual demos
    demo_urgency_volatility()
    demo_silent_area_monitor()
    demo_dispatcher_load_manager()
    
    # Integrated demo
    demo_integrated_pipeline()
    
    print("\n" + "=" * 80)
    print("🎯 PITCH TO JUDGES")
    print("=" * 80)
    print("""
    "Once core extraction was stable, we shifted focus from message-level NLP 
    to situation-level intelligence, introducing:
    
    • Temporal escalation (urgency volatility)
    • Silence-aware risk detection (negative signal awareness)
    • Dispatcher cognitive load control (decision friction management)
    
    This transforms GRASP from a text processing tool into a complete 
    disaster intelligence system that reasons about patterns, gaps, and 
    human performance — not just extracting entities."
    """)
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
