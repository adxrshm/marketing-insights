"""
AI Marketing Tools - Minimal, flexible tools for AI agent
AI decides what calculations to perform
"""

import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta


class AIMarketingTools:
    """
    Minimal tool set - provides data access, not pre-calculated insights.
    AI agent decides what to calculate and how to analyze.
    """
    
    def __init__(self, sheets: Dict[str, pd.DataFrame], metadata: Dict):
        self.sheets = sheets
        self.metadata = metadata
    
    def get_raw_data(self, sheet_name: str, date_filter: Optional[Dict] = None,
                     filters: Optional[Dict] = None, columns: Optional[List[str]] = None,
                     limit: int = 10000) -> Dict:
        """
        Get raw data from a sheet. Returns actual data for AI to analyze.
        
        Args:
            sheet_name: Name of the sheet
            date_filter: {column: str, start_date: str, end_date: str}
            filters: Additional filters {column: value}
            columns: Specific columns to return
            limit: Max rows
            
        Returns:
            Dict with data and metadata
        """
        if sheet_name not in self.sheets:
            return {
                'error': f'Sheet "{sheet_name}" not found',
                'available_sheets': list(self.sheets.keys())
            }
        
        df = self.sheets[sheet_name].copy()
        
        # Apply date filter if provided
        if date_filter:
            date_col = date_filter.get('column')
            start_date = date_filter.get('start_date')
            end_date = date_filter.get('end_date')
            
            if date_col and date_col in df.columns:
                df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
                
                if start_date:
                    df = df[df[date_col] >= pd.to_datetime(start_date)]
                if end_date:
                    df = df[df[date_col] <= pd.to_datetime(end_date)]
        
        # Apply additional filters
        if filters:
            for col, value in filters.items():
                if col in df.columns:
                    if isinstance(value, list):
                        df = df[df[col].isin(value)]
                    else:
                        df = df[df[col] == value]
        
        # Select columns
        if columns:
            valid_cols = [c for c in columns if c in df.columns]
            if valid_cols:
                df = df[valid_cols]
        
        # Limit results
        df = df.head(limit)
        
        return {
            'sheet': sheet_name,
            'rows_returned': len(df),
            'columns': list(df.columns),
            'data': df.to_dict('records')
        }
    
    def execute_calculation(self, sheet_name: str, operation: str,
                           group_by: Optional[List[str]] = None,
                           aggregations: Optional[Dict[str, str]] = None,
                           filters: Optional[Dict] = None,
                           sort_by: Optional[str] = None,
                           ascending: bool = False,
                           limit: Optional[int] = None) -> Dict:
        """
        Execute flexible calculations on data.
        AI specifies what operation to perform.
        
        Args:
            sheet_name: Sheet to operate on
            operation: Type of operation ('groupby', 'sum', 'mean', 'aggregate', etc.)
            group_by: Columns to group by
            aggregations: {column: 'sum'|'mean'|'count'|'min'|'max'}
            filters: Pre-filter data
            sort_by: Column to sort by
            ascending: Sort order
            limit: Limit results
            
        Returns:
            Calculation results
        """
        if sheet_name not in self.sheets:
            return {'error': f'Sheet "{sheet_name}" not found'}
        
        df = self.sheets[sheet_name].copy()
        
        # Apply filters first
        if filters:
            for col, value in filters.items():
                if col in df.columns:
                    if isinstance(value, list):
                        df = df[df[col].isin(value)]
                    else:
                        df = df[df[col] == value]
        
        try:
            # Execute operation based on type
            if operation == 'groupby' and group_by and aggregations:
                # Standard groupby with aggregations
                result = df.groupby(group_by).agg(aggregations).reset_index()
                
            elif operation == 'sum':
                # Sum all numeric columns
                if group_by:
                    result = df.groupby(group_by).sum(numeric_only=True).reset_index()
                else:
                    result = df.sum(numeric_only=True).to_frame().T
                    
            elif operation == 'mean':
                if group_by:
                    result = df.groupby(group_by).mean(numeric_only=True).reset_index()
                else:
                    result = df.mean(numeric_only=True).to_frame().T
                    
            elif operation == 'count':
                if group_by:
                    result = df.groupby(group_by).size().reset_index(name='count')
                else:
                    result = pd.DataFrame({'count': [len(df)]})
                    
            elif operation == 'aggregate' and aggregations:
                # Custom aggregation
                result = df.agg(aggregations).to_frame().T
                
            else:
                return {
                    'error': f'Unsupported operation "{operation}" or missing parameters',
                    'supported': ['groupby', 'sum', 'mean', 'count', 'aggregate']
                }
            
            # Sort if requested
            if sort_by and sort_by in result.columns:
                result = result.sort_values(sort_by, ascending=ascending)
            
            # Limit if requested
            if limit:
                result = result.head(limit)
            
            return {
                'operation': operation,
                'rows': len(result),
                'columns': list(result.columns),
                'data': result.to_dict('records')
            }
            
        except Exception as e:
            return {
                'error': f'Calculation failed: {str(e)}',
                'operation': operation,
                'parameters': {
                    'group_by': group_by,
                    'aggregations': aggregations
                }
            }
    
    def compare_time_periods(self, sheet_name: str, date_column: str,
                            period1_days: int, period2_days: int,
                            metrics: List[str],
                            group_by: Optional[List[str]] = None) -> Dict:
        """
        Compare two time periods. Returns data for both periods for AI to analyze.
        
        Args:
            sheet_name: Sheet to analyze
            date_column: Date column name
            period1_days: Days back for period 1 (most recent)
            period2_days: Days back for period 2 (comparison)
            metrics: Metrics to compare
            group_by: Optional grouping
            
        Returns:
            Data for both periods
        """
        if sheet_name not in self.sheets:
            return {'error': f'Sheet "{sheet_name}" not found'}
        
        df = self.sheets[sheet_name].copy()
        
        if date_column not in df.columns:
            return {'error': f'Date column "{date_column}" not found'}
        
        # Parse dates
        df[date_column] = pd.to_datetime(df[date_column], errors='coerce')
        df = df.dropna(subset=[date_column])
        
        if len(df) == 0:
            return {'error': 'No valid dates found'}
        
        # Calculate date ranges
        latest_date = df[date_column].max()
        
        period1_start = latest_date - timedelta(days=period1_days - 1)
        period1_end = latest_date
        
        period2_start = latest_date - timedelta(days=period1_days + period2_days - 1)
        period2_end = latest_date - timedelta(days=period1_days)
        
        # Filter periods
        period1_data = df[(df[date_column] >= period1_start) & 
                          (df[date_column] <= period1_end)]
        period2_data = df[(df[date_column] >= period2_start) & 
                          (df[date_column] <= period2_end)]
        
        # Aggregate metrics
        valid_metrics = [m for m in metrics if m in df.columns]
        
        if not valid_metrics:
            return {'error': f'No valid metrics found. Available: {list(df.columns)}'}
        
        try:
            if group_by:
                # Group and aggregate
                agg_dict = {m: 'sum' for m in valid_metrics}
                
                period1_agg = period1_data.groupby(group_by).agg(agg_dict).reset_index()
                period2_agg = period2_data.groupby(group_by).agg(agg_dict).reset_index()
                
                return {
                    'comparison': 'grouped',
                    'group_by': group_by,
                    'period1': {
                        'date_range': f"{period1_start.date()} to {period1_end.date()}",
                        'rows': len(period1_agg),
                        'data': period1_agg.to_dict('records')
                    },
                    'period2': {
                        'date_range': f"{period2_start.date()} to {period2_end.date()}",
                        'rows': len(period2_agg),
                        'data': period2_agg.to_dict('records')
                    }
                }
            else:
                # Overall totals
                period1_totals = {m: period1_data[m].sum() for m in valid_metrics}
                period2_totals = {m: period2_data[m].sum() for m in valid_metrics}
                
                # Calculate changes
                changes = {}
                for metric in valid_metrics:
                    p1_val = period1_totals[metric]
                    p2_val = period2_totals[metric]
                    
                    if p2_val != 0:
                        pct_change = ((p1_val - p2_val) / p2_val) * 100
                    else:
                        pct_change = 0 if p1_val == 0 else 100
                    
                    changes[metric] = {
                        'period1_value': float(p1_val),
                        'period2_value': float(p2_val),
                        'absolute_change': float(p1_val - p2_val),
                        'percent_change': float(pct_change)
                    }
                
                return {
                    'comparison': 'overall',
                    'period1': {
                        'date_range': f"{period1_start.date()} to {period1_end.date()}",
                        'rows': len(period1_data)
                    },
                    'period2': {
                        'date_range': f"{period2_start.date()} to {period2_end.date()}",
                        'rows': len(period2_data)
                    },
                    'metrics': changes
                }
                
        except Exception as e:
            return {'error': f'Comparison failed: {str(e)}'}
    
    def get_available_columns(self, sheet_name: str) -> Dict:
        """
        Get column information for a sheet.
        Helps AI understand what data is available.
        
        Args:
            sheet_name: Sheet to inspect
            
        Returns:
            Column names and types
        """
        if sheet_name not in self.sheets:
            return {
                'error': f'Sheet "{sheet_name}" not found',
                'available_sheets': list(self.sheets.keys())
            }
        
        df = self.sheets[sheet_name]
        
        # Get column info
        columns_info = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            non_null = df[col].notna().sum()
            total = len(df)
            
            # Classify column type
            if dtype.startswith('int') or dtype.startswith('float'):
                col_type = 'numeric'
                sample_values = df[col].dropna().head(3).tolist()
            elif dtype == 'object':
                col_type = 'text'
                sample_values = df[col].dropna().head(3).tolist()
            elif 'datetime' in dtype:
                col_type = 'date'
                sample_values = df[col].dropna().head(3).astype(str).tolist()
            else:
                col_type = 'other'
                sample_values = []
            
            columns_info.append({
                'name': col,
                'type': col_type,
                'dtype': dtype,
                'non_null_count': int(non_null),
                'null_count': int(total - non_null),
                'sample_values': sample_values
            })
        
        return {
            'sheet': sheet_name,
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'columns': columns_info
        }