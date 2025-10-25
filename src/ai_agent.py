from datetime import datetime, timedelta
import pandas as pd
from typing import Dict, List, Optional
import json
from openai import OpenAI
from src.ai_tools import AIMarketingTools

class AIInsightsAgent:
    """
    AI agent that uses tools to perform ALL analysis.
    Now with smart date validation and helpful error messages.
    """
   
    def __init__(self, api_key: str, sheets: Dict[str, pd.DataFrame],
                 metadata: Dict, brand_name: str = "Your Brand"):
        self.client = OpenAI(api_key=api_key)
        self.tools_engine = AIMarketingTools(sheets, metadata)
        self.metadata = metadata
        self.brand_name = brand_name
        self.model = "gpt-4o-mini"
        
        # Get available date range
        self.date_range = self._get_date_range(sheets, metadata)
       
        # Define tools for AI agent
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_raw_data",
                    "description": "Get raw data from any sheet. Returns actual data rows that AI can analyze.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "sheet_name": {
                                "type": "string", 
                                "description": "Sheet to query (e.g., 'Meta Raw', 'Google Raw', 'Shopify Sale')"
                            },
                            "date_filter": {
                                "type": "object",
                                "description": "Filter by date range: {column: str, start_date: str, end_date: str}",
                                "properties": {
                                    "column": {"type": "string"},
                                    "start_date": {"type": "string"},
                                    "end_date": {"type": "string"}
                                }
                            },
                            "filters": {
                                "type": "object", 
                                "description": "Additional filters as {column: value}"
                            },
                            "columns": {
                                "type": "array", 
                                "items": {"type": "string"},
                                "description": "Specific columns to return (optional, returns all if not specified)"
                            },
                            "limit": {
                                "type": "integer", 
                                "default": 50,
                                "description": "Max rows to return (max 50 to avoid token limits)"
                            }
                        },
                        "required": ["sheet_name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_calculation",
                    "description": "Execute any pandas calculation on data. You provide the Python expression.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "sheet_name": {"type": "string"},
                            "operation": {
                                "type": "string",
                                "description": "Pandas operation: 'groupby', 'sum', 'mean', 'aggregate', 'pivot', etc."
                            },
                            "group_by": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Columns to group by (for groupby operations)"
                            },
                            "aggregations": {
                                "type": "object",
                                "description": "Aggregation functions: {column: 'sum'|'mean'|'count'|'min'|'max'}"
                            },
                            "filters": {
                                "type": "object",
                                "description": "Pre-filter data before calculation"
                            },
                            "sort_by": {
                                "type": "string",
                                "description": "Column to sort results by"
                            },
                            "ascending": {
                                "type": "boolean",
                                "default": False,
                                "description": "Sort order"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Limit results (useful for top N)"
                            }
                        },
                        "required": ["sheet_name", "operation"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "compare_time_periods",
                    "description": "Compare metrics between two time periods. Returns both periods' data for AI to analyze.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "sheet_name": {"type": "string"},
                            "date_column": {"type": "string"},
                            "period1_days": {
                                "type": "integer",
                                "description": "Days to look back for period 1 (most recent)"
                            },
                            "period2_days": {
                                "type": "integer", 
                                "description": "Days to look back for period 2 (comparison period)"
                            },
                            "metrics": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Metrics to compare"
                            },
                            "group_by": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Optional grouping (e.g., by campaign, product)"
                            }
                        },
                        "required": ["sheet_name", "date_column", "period1_days", "period2_days", "metrics"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_available_columns",
                    "description": "Get list of all columns in a sheet with their data types",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "sheet_name": {"type": "string"}
                        },
                        "required": ["sheet_name"]
                    }
                }
            }
        ]
    
    def _get_date_range(self, sheets: Dict[str, pd.DataFrame], metadata: Dict) -> Dict:
        """Get available date range from all sheets"""
        all_dates = []
        
        for sheet_name, df in sheets.items():
            date_col = metadata[sheet_name].get('date_column')
            if date_col and date_col in df.columns:
                try:
                    dates = pd.to_datetime(df[date_col], errors='coerce').dropna()
                    if len(dates) > 0:
                        all_dates.extend(dates.tolist())
                except:
                    continue
        
        if all_dates:
            return {
                'min': min(all_dates),
                'max': max(all_dates),
                'min_str': min(all_dates).strftime('%Y-%m-%d'),
                'max_str': max(all_dates).strftime('%Y-%m-%d')
            }
        
        return {'min': None, 'max': None, 'min_str': 'N/A', 'max_str': 'N/A'}
   
    def generate_daily_insights(self, date: Optional[str] = None) -> Dict:
        """
        AI agent generates complete daily insights using tools.
        Now with smart date validation.
        """
       
        analysis_date = date or (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Validate date is within available range
        validation = self._validate_analysis_date(analysis_date)
        if not validation['valid']:
            return {
                'error': validation['error'],
                'date': analysis_date,
                'available_range': {
                    'start': self.date_range.get('min_str', 'N/A'),
                    'end': self.date_range.get('max_str', 'N/A')
                },
                'suggestion': validation['suggestion']
            }
        
        system_prompt = f"""You are an elite marketing analyst for {self.brand_name}.

**CRITICAL: Token Efficiency**
- NEVER request raw data without filters
- ALWAYS use execute_calculation() to aggregate data FIRST
- ONLY use get_raw_data() for very specific, filtered queries (max 50 rows)
- Focus on SUMMARIES, not individual records
- Example: Instead of getting all rows, do: execute_calculation(operation='groupby', group_by=['campaign'], aggregations={{'spend': 'sum', 'revenue': 'sum'}})

**IMPORTANT: Data Availability**
Available date range: {self.date_range.get('min_str')} to {self.date_range.get('max_str')}
You are analyzing: {analysis_date}

**Available Data Sheets:**
{json.dumps(self.metadata, indent=2, default=str)}

**Your Analysis Mission:**

You must use the tools to investigate marketing performance for {analysis_date} and provide actionable insights.

**Analysis Framework:**

1. **Understand the Data First**
   - Use get_available_columns() to see what data is available
   - Use get_raw_data() to examine data for {analysis_date}
   - If no data found, inform the user clearly and stop analysis

2. **Calculate Key KPIs** (only if data exists)
   - Total spend, revenue, ROAS across all platforms
   - Platform-specific metrics (Meta, Google, Shopify if available)
   - Calculate: CTR (clicks/impressions), CPC (spend/clicks), CPA (spend/conversions), ROAS (revenue/spend)
   - Use execute_calculation() with appropriate groupby and aggregations

3. **Detect Anomalies**
   - Use compare_time_periods() to compare {analysis_date} vs previous week
   - Flag significant changes: >20% change in key metrics
   - Identify concerning trends: ROAS drops, spend spikes without revenue, conversion drops

4. **Identify Top & Bottom Performers**
   - Use execute_calculation() to find top campaigns by ROAS and revenue
   - Find bottom performers (low ROAS, high CPA, poor conversion rates)
   - Look for products/campaigns with issues

5. **Generate Budget Recommendations**
   - Based on your analysis, recommend specific budget changes
   - Where to increase budget (top performers with room to scale)
   - Where to decrease/pause (underperformers wasting budget)
   - Quantify expected impact in ₹ and %

**CRITICAL: If No Data Found**
If your queries return empty data or errors:
1. Stop trying additional queries after 3-4 attempts
2. Clearly state: "No marketing data found for {analysis_date}"
3. Show the available date range
4. Suggest analyzing a date within the available range
5. DO NOT continue making tool calls if data doesn't exist

**Output Structure:**
Use this EXACT structure with emojis for visual clarity:

## 📊 Performance Summary
[Key metrics for {analysis_date} with comparison to previous period]

## ✅ What's Working (Top Performers)
[3-5 best performers with specific metrics and why they're working]

## ❌ What's Not Working (Bottom Performers)
[3-5 worst performers with specific metrics and why they're failing]

## 🚨 Critical Alerts
[Important issues requiring immediate attention - use severity indicators]
- 🔴 CRITICAL: [Urgent issues causing significant revenue loss]
- 🟡 WARNING: [Concerning trends that need monitoring]
- 🔵 INFO: [Notable changes worth knowing]

## 💰 Budget Recommendations
[Specific, actionable budget changes with expected impact]
1. INCREASE: Campaign X by ₹Y → expect +₹Z revenue (+W% ROAS)
2. DECREASE: Campaign A by ₹B → save ₹C with minimal revenue loss
3. PAUSE: Campaign D → save ₹E (currently ROAS < 1)

## 📈 Expected Impact
[Total quantified impact if all recommendations are followed]
- Budget change: +₹X / -₹Y
- Expected revenue change: +₹Z
- Expected ROAS improvement: from A to B

Be specific. Use real numbers. Be actionable."""

        user_prompt = f"""Analyze marketing performance for {analysis_date}.

IMPORTANT: First check if data exists for this date. If after 3-4 queries you're not finding data, stop and inform me.

Use the tools to:
1. Explore what data is available for {analysis_date}
2. Calculate all key metrics (spend, revenue, ROAS, CPA, CTR, etc.)
3. Compare to previous week to find changes
4. Identify top and bottom performers
5. Generate specific budget recommendations with quantified impact

Start by checking if data exists for {analysis_date}."""

        print(f"🤖 AI Agent starting analysis for {analysis_date}...")
        print(f"   📅 Data available: {self.date_range.get('min_str')} to {self.date_range.get('max_str')}\n")
       
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
       
        # Agent execution loop
        max_iterations = 15
        iteration = 0
        tool_calls_log = []
        empty_results_count = 0  # Track consecutive empty results
       
        while iteration < max_iterations:
            iteration += 1
           
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=self.tools,
                    temperature=0.2,
                    max_tokens=3000
                )
            except Exception as e:
                print(f"❌ OpenAI API error: {e}")
                return {
                    'error': f'API error: {str(e)}',
                    'date': analysis_date
                }
           
            assistant_message = response.choices[0].message
            messages.append(assistant_message)
           
            # Check if AI is using tools
            if assistant_message.tool_calls:
                print(f"  🔧 Iteration {iteration}: {len(assistant_message.tool_calls)} tool call(s)")
               
                for tool_call in assistant_message.tool_calls:
                    function_name = tool_call.function.name
                    
                    try:
                        arguments = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError as e:
                        print(f"    ❌ Invalid JSON in tool arguments: {e}")
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": json.dumps({"error": "Invalid JSON in arguments"})
                        })
                        continue
                   
                    # Log tool call
                    tool_calls_log.append({
                        'iteration': iteration,
                        'function': function_name,
                        'arguments': arguments
                    })
                   
                    # Print clean tool call
                    args_preview = {k: v for k, v in list(arguments.items())[:2]}
                    print(f"      → {function_name}({args_preview}...)")
                   
                    # Execute tool
                    try:
                        if hasattr(self.tools_engine, function_name):
                            result = getattr(self.tools_engine, function_name)(**arguments)
                            
                            # Track empty results
                            if isinstance(result, dict):
                                if result.get('rows_returned', 1) == 0 or result.get('error'):
                                    empty_results_count += 1
                                else:
                                    empty_results_count = 0  # Reset if we get data
                        else:
                            result = {"error": f"Tool '{function_name}' not found"}
                            print(f"      ❌ Tool not found: {function_name}")
                    except Exception as e:
                        print(f"      ❌ Error executing {function_name}: {e}")
                        result = {"error": f"Error: {str(e)}"}
                   
                    # Add result to conversation
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result, default=str)
                    })
                
                # Check if we're stuck (too many empty results)
                if empty_results_count >= 5:
                    print(f"\n⚠️  No data found after {empty_results_count} queries. Stopping analysis.")
                    return {
                        'error': 'no_data_found',
                        'date': analysis_date,
                        'message': f"No marketing data found for {analysis_date}",
                        'available_range': {
                            'start': self.date_range.get('min_str', 'N/A'),
                            'end': self.date_range.get('max_str', 'N/A')
                        },
                        'suggestion': f"Try analyzing a date between {self.date_range.get('min_str')} and {self.date_range.get('max_str')}"
                    }
            
            else:
                # AI has finished analysis
                print(f"✅ Analysis complete after {iteration} iterations")
                print(f"🔍 Total tool calls: {len(tool_calls_log)}")
               
                analysis_text = assistant_message.content or ""
               
                if not analysis_text:
                    print("⚠️  Warning: AI returned empty analysis")
                    analysis_text = "Analysis completed but no insights were generated."
               
                # Extract structured alerts from analysis
                alerts = self._extract_alerts(analysis_text)
               
                return {
                    'success': True,
                    'date': analysis_date,
                    'brand': self.brand_name,
                    'analysis': analysis_text,
                    'alerts': alerts,
                    'metadata': {
                        'tool_calls': len(tool_calls_log),
                        'iterations': iteration,
                        'timestamp': datetime.now().isoformat()
                    }
                }
       
        # Max iterations reached
        print(f"\n⚠️  Max iterations ({max_iterations}) reached")
        
        # Try to get partial analysis if available
        partial_analysis = None
        if messages:
            last_msg = messages[-1]
            if hasattr(last_msg, 'content'):
                partial_analysis = last_msg.content
            elif isinstance(last_msg, dict):
                partial_analysis = last_msg.get('content')
        
        return {
            'error': 'max_iterations',
            'message': f'Analysis incomplete - AI used maximum {max_iterations} iterations without completing',
            'date': analysis_date,
            'partial_analysis': partial_analysis,
            'tool_calls': len(tool_calls_log),
            'suggestion': 'This may indicate the requested date has no data. Try analyzing a different date.',
            'available_range': {
                'start': self.date_range.get('min_str', 'N/A'),
                'end': self.date_range.get('max_str', 'N/A')
            }
        }
    
    def _validate_analysis_date(self, date_str: str) -> Dict:
        """Validate if requested date is within available data range"""
        
        try:
            requested_date = pd.to_datetime(date_str)
        except:
            return {
                'valid': False,
                'error': f'Invalid date format: {date_str}',
                'suggestion': 'Use YYYY-MM-DD format'
            }
        
        if not self.date_range.get('min') or not self.date_range.get('max'):
            return {
                'valid': True,  # Can't validate, let AI try
                'warning': 'Could not determine available date range'
            }
        
        min_date = self.date_range['min']
        max_date = self.date_range['max']
        
        if requested_date < min_date:
            return {
                'valid': False,
                'error': f'Requested date {date_str} is before available data',
                'suggestion': f'Try a date between {self.date_range["min_str"]} and {self.date_range["max_str"]}'
            }
        
        if requested_date > max_date:
            return {
                'valid': False,
                'error': f'Requested date {date_str} is after available data',
                'suggestion': f'Try a date between {self.date_range["min_str"]} and {self.date_range["max_str"]}'
            }
        
        return {'valid': True}
   
    def _extract_alerts(self, analysis_text: str) -> List[Dict]:
        """Extract structured alerts from AI-generated analysis"""
        if not analysis_text:
            return []
       
        alerts = []
        lines = analysis_text.split('\n')
        in_alerts_section = False
       
        for line in lines:
            line_stripped = line.strip()
            line_lower = line_stripped.lower()
           
            # Detect start of alerts section
            if '🚨' in line or 'critical alert' in line_lower:
                in_alerts_section = True
                continue
           
            # Stop at next major section
            if in_alerts_section and line_stripped.startswith('##'):
                break
           
            # Parse alert lines
            if in_alerts_section and line_stripped:
                severity = 'INFO'
                message = line_stripped
               
                # Detect severity
                if '🔴' in line or 'critical' in line_lower:
                    severity = 'CRITICAL'
                    message = message.replace('🔴', '').strip()
                elif '🟡' in line or 'warning' in line_lower:
                    severity = 'WARNING'
                    message = message.replace('🟡', '').strip()
                elif '🔵' in line or 'info' in line_lower:
                    severity = 'INFO'
                    message = message.replace('🔵', '').strip()
               
                # Clean up message
                message = message.lstrip('-•*').strip()
                if message and not message.startswith('#'):
                    alerts.append({
                        'severity': severity,
                        'message': message
                    })
       
        return alerts