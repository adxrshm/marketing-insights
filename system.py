"""
Marketing Insights & Alerts System
Orchestrates: Data Loading → AI Analysis → Slack Reporting
"""
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Optional
import json
from pathlib import Path
import requests

from src.data_loader import DataLoader
from src.ai_agent import AIInsightsAgent
from config import Config


class SlackReporter:
    """Send AI-generated insights to Slack"""
    
    def __init__(self, webhook_url: Optional[str]):
        self.webhook_url = webhook_url
    
    def send_report(self, insights: Dict, brand_name: str) -> bool:
        """Send daily insights to Slack with formatted alerts"""
        
        if not self.webhook_url:
            return False
        
        analysis = insights.get('analysis', '')
        alerts = insights.get('alerts', [])
        date = insights.get('date', 'Unknown')
        metadata = insights.get('metadata', {})
        
        # Build Slack blocks
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📊 {brand_name} - Daily Marketing Insights",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Date:* {date}\n*Generated:* {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                }
            },
            {"type": "divider"}
        ]
        
        # Critical alerts first
        critical_alerts = [a for a in alerts if a['severity'] == 'CRITICAL']
        if critical_alerts:
            alerts_text = "\n".join([f"🔴 {a['message']}" for a in critical_alerts[:3]])
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*🚨 Critical Alerts*\n{alerts_text}"
                }
            })
            blocks.append({"type": "divider"})
        
        # Split analysis into sections
        sections = self._split_analysis(analysis)
        
        for section in sections[:8]:  # Slack block limit
            if section.strip():
                section_clean = section.replace('##', '*').replace('**', '*')
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": section_clean[:3000]  # Slack text limit
                    }
                })
        
        # Footer
        blocks.append({"type": "divider"})
        blocks.append({
            "type": "context",
            "elements": [{
                "type": "mrkdwn",
                "text": f"🤖 AI Analysis | {metadata.get('tool_calls', 0)} queries | {metadata.get('iterations', 0)} iterations"
            }]
        })
        
        # Send
        try:
            response = requests.post(
                self.webhook_url,
                json={"blocks": blocks},
                timeout=10
            )
            
            if response.status_code == 200:
                print("   ✅ Sent to Slack")
                return True
            else:
                print(f"   ❌ Slack error: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ Slack failed: {e}")
            return False
    
    def _split_analysis(self, analysis: str) -> list:
        """Split analysis by headers"""
        sections = []
        current = []
        
        for line in analysis.split('\n'):
            if line.strip().startswith('##'):
                if current:
                    sections.append('\n'.join(current))
                current = [line]
            else:
                current.append(line)
        
        if current:
            sections.append('\n'.join(current))
        
        return sections


class InsightsAlertsSystem:
    """
    Complete Marketing Insights & Alerts System
    
    Flow:
    1. Load data from Excel
    2. AI analyzes using tools
    3. Generate insights & alerts
    4. Save to file
    5. Send to Slack (optional)
    """
    
    def __init__(self, excel_path: str, openai_api_key: str,
                 brand_name: str = "Your Brand",
                 slack_webhook: Optional[str] = None):
        
        print("\n" + "="*70)
        print("🚀 MARKETING INSIGHTS & ALERTS SYSTEM")
        print(f"   Brand: {brand_name}")
        print("="*70)
        
        # Validate config
        if not Config.validate():
            raise ValueError("Invalid configuration")
        
        Config.print_config()
        
        # Load data
        print("📁 Loading data...")
        self.loader = DataLoader(excel_path)
        self.sheets = self.loader.load_all_sheets()
        self.metadata = self.loader.metadata
        self.brand_name = brand_name
        
        # Show data summary
        date_range = self.loader.get_date_range()
        print(f"   📅 Date range: {date_range['start']} to {date_range['end']}")
        print(f"   📊 Total sheets: {len(self.sheets)}")
        
        # Initialize AI agent
        print("\n🤖 Initializing AI Agent...")
        self.ai_agent = AIInsightsAgent(
            api_key=openai_api_key,
            sheets=self.sheets,
            metadata=self.metadata,
            brand_name=brand_name
        )
        print("   ✅ AI Agent ready")
        
        # Initialize Slack
        self.slack = SlackReporter(slack_webhook)
        if slack_webhook:
            print("   ✅ Slack integration enabled")
        
        print("\n" + "="*70)
        print("✅ SYSTEM READY")
        print("="*70)
    
    def run_daily_analysis(self, date: Optional[str] = None,
                          send_to_slack: bool = True) -> Dict:
        """
        Run complete daily analysis
        
        This executes:
        - C.1: KPI computation & anomaly detection (AI-driven)
        - C.2: Performance summarization (AI-driven)
        - C.3: Alert generation (structured output)
        
        Args:
            date: Date to analyze (default: yesterday)
            send_to_slack: Send report to Slack if configured
            
        Returns:
            Complete insights dictionary
        """
        
        analysis_date = date or (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        print("\n" + "="*70)
        print(f"📊 RUNNING DAILY ANALYSIS: {analysis_date}")
        print("="*70 + "\n")
        
        # AI generates insights (C.1, C.2, C.3)
        print("🤖 AI Agent analyzing data...\n")
        insights = self.ai_agent.generate_daily_insights(date=analysis_date)
        
        # Handle errors with helpful messages
        if insights.get('error'):
            error_type = insights.get('error')
            
            if error_type == 'no_data_found':
                print(f"\n" + "="*70)
                print("📅 NO DATA FOUND")
                print("="*70)
                print(f"\n❌ {insights.get('message')}")
                print(f"\n📊 Available Data Range:")
                available = insights.get('available_range', {})
                print(f"   From: {available.get('start', 'N/A')}")
                print(f"   To: {available.get('end', 'N/A')}")
                print(f"\n💡 Suggestion: {insights.get('suggestion')}")
                print("="*70)
            
            elif error_type == 'max_iterations':
                print(f"\n" + "="*70)
                print("⚠️  ANALYSIS TIMEOUT")
                print("="*70)
                print(f"\n{insights.get('message')}")
                print(f"\n💡 {insights.get('suggestion')}")
                print(f"\n📊 Available Data Range:")
                available = insights.get('available_range', {})
                print(f"   From: {available.get('start', 'N/A')}")
                print(f"   To: {available.get('end', 'N/A')}")
                print("="*70)
            
            else:
                print(f"\n❌ Analysis Error: {insights.get('error')}")
                if 'available_range' in insights:
                    print(f"\n📊 Available dates: {insights['available_range']['start']} to {insights['available_range']['end']}")
                if 'suggestion' in insights:
                    print(f"💡 {insights['suggestion']}")
            
            return insights
        
        # Print analysis to console
        print("\n" + "="*70)
        print("📋 ANALYSIS RESULTS")
        print("="*70)
        print(insights['analysis'])
        print("="*70)
        
        # Print alerts summary
        alerts = insights.get('alerts', [])
        if alerts:
            print(f"\n🚨 Alerts Generated: {len(alerts)}")
            for alert in alerts[:5]:
                severity_icon = {'CRITICAL': '🔴', 'WARNING': '🟡', 'INFO': '🔵'}.get(alert['severity'], '⚪')
                print(f"   {severity_icon} [{alert['severity']}] {alert['message'][:80]}...")
        
        # Print metadata
        metadata = insights.get('metadata', {})
        print(f"\n🔍 Analysis Metadata:")
        print(f"   Tool calls: {metadata.get('tool_calls', 0)}")
        print(f"   Iterations: {metadata.get('iterations', 0)}")
        print(f"   Timestamp: {metadata.get('timestamp', 'N/A')}")
        
        # Save to file
        print(f"\n💾 Saving report...")
        self._save_report(insights, analysis_date)
        
        # Send to Slack (C.3: Alert distribution)
        if send_to_slack and self.slack.webhook_url:
            print(f"\n📤 Sending to Slack...")
            self.slack.send_report(insights, self.brand_name)
        
        print("\n" + "="*70)
        print("✅ ANALYSIS COMPLETE")
        print("="*70 + "\n")
        
        return insights
    
    def _save_report(self, insights: Dict, date: str):
        """Save report and alerts to files"""
        
        # Ensure reports directory exists
        Config.REPORTS_DIR.mkdir(exist_ok=True)
        
        brand_slug = self.brand_name.lower().replace(' ', '_')
        
        # Save full report
        report_file = Config.REPORTS_DIR / f"{brand_slug}_report_{date}.txt"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(f"{self.brand_name} - Marketing Insights Report\n")
            f.write(f"{'='*70}\n")
            f.write(f"Date: {date}\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*70}\n\n")
            f.write(insights['analysis'])
            f.write(f"\n\n{'='*70}\n")
            
            metadata = insights.get('metadata', {})
            f.write(f"AI Agent Metadata:\n")
            f.write(f"  Tool calls: {metadata.get('tool_calls', 0)}\n")
            f.write(f"  Iterations: {metadata.get('iterations', 0)}\n")
            f.write(f"  Timestamp: {metadata.get('timestamp', 'N/A')}\n")
        
        print(f"   ✅ Report: {report_file}")
        
        # Save alerts separately
        alerts = insights.get('alerts', [])
        if alerts:
            alerts_file = Config.REPORTS_DIR / f"{brand_slug}_alerts_{date}.json"
            with open(alerts_file, 'w') as f:
                json.dump({
                    'date': date,
                    'brand': self.brand_name,
                    'total_alerts': len(alerts),
                    'alerts': alerts,
                    'generated_at': datetime.now().isoformat()
                }, f, indent=2)
            
            print(f"   ✅ Alerts: {alerts_file}")
    
    def get_data_summary(self) -> Dict:
        """Get summary of loaded data"""
        return {
            'brand': self.brand_name,
            'sheets': list(self.sheets.keys()),
            'date_range': self.loader.get_date_range(),
            'metadata': self.metadata
        }