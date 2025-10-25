"""
Data Loader - Dynamically load marketing data from Excel
"""
import pandas as pd
from datetime import datetime
from typing import Dict, Optional
import os


class DataLoader:
    """Load and prepare marketing data for AI analysis"""
    
    def __init__(self, excel_path: str):
        self.excel_path = excel_path
        self.sheets = {}
        self.metadata = {}
    
    def load_all_sheets(self) -> Dict[str, pd.DataFrame]:
        """
        Load all sheets from Excel file.
        Auto-detects date columns and data types.
        """
        
        if not os.path.exists(self.excel_path):
            raise FileNotFoundError(f"Excel file not found: {self.excel_path}")
        
        print(f"   Loading from: {self.excel_path}")
        
        try:
            excel_file = pd.ExcelFile(self.excel_path)
        except Exception as e:
            raise ValueError(f"Failed to open Excel file: {e}")
        
        for sheet_name in excel_file.sheet_names:
            try:
                # Read sheet
                df = pd.read_excel(self.excel_path, sheet_name=sheet_name)
                
                # Clean column names (remove extra spaces)
                df.columns = df.columns.str.strip()
                
                # Store sheet
                self.sheets[sheet_name] = df
                
                # Detect date column
                date_col = self._detect_date_column(df)
                
                # Build metadata for AI
                self.metadata[sheet_name] = {
                    'rows': len(df),
                    'columns': list(df.columns),
                    'date_column': date_col,
                    'numeric_columns': df.select_dtypes(include=['int64', 'float64']).columns.tolist(),
                    'text_columns': df.select_dtypes(include=['object']).columns.tolist(),
                    'date_columns': df.select_dtypes(include=['datetime64']).columns.tolist()
                }
                
                print(f"      ✅ {sheet_name}: {len(df):,} rows × {len(df.columns)} cols")
                
            except Exception as e:
                print(f"      ⚠️  {sheet_name}: Error - {e}")
        
        if not self.sheets:
            raise ValueError("No sheets loaded successfully")
        
        return self.sheets
    
    def _detect_date_column(self, df: pd.DataFrame) -> Optional[str]:
        """
        Auto-detect the primary date column.
        Looks for common date column names.
        """
        date_keywords = [
            'date', 'day', 'time', 'reporting', 'period', 
            'timestamp', 'created', 'updated'
        ]
        
        # First check for datetime columns
        datetime_cols = df.select_dtypes(include=['datetime64']).columns
        if len(datetime_cols) > 0:
            return datetime_cols[0]
        
        # Check column names
        for col in df.columns:
            col_lower = str(col).lower()
            if any(keyword in col_lower for keyword in date_keywords):
                # Try to parse as date
                try:
                    pd.to_datetime(df[col].dropna().iloc[0])
                    return col
                except:
                    continue
        
        return None
    
    def get_date_range(self) -> Dict:
        """Get overall date range across all sheets"""
        
        all_dates = []
        
        for sheet_name, df in self.sheets.items():
            date_col = self.metadata[sheet_name].get('date_column')
            
            if date_col and date_col in df.columns:
                try:
                    dates = pd.to_datetime(df[date_col], errors='coerce').dropna()
                    if len(dates) > 0:
                        all_dates.extend(dates.tolist())
                except:
                    continue
        
        if all_dates:
            min_date = min(all_dates)
            max_date = max(all_dates)
            
            return {
                'start': min_date.strftime('%Y-%m-%d'),
                'end': max_date.strftime('%Y-%m-%d'),
                'total_days': (max_date - min_date).days + 1,
                'min_date': min_date,
                'max_date': max_date
            }
        
        return {
            'start': 'N/A',
            'end': 'N/A',
            'total_days': 0,
            'min_date': None,
            'max_date': None
        }
    
    def get_date_range(self) -> Dict:
        """Get overall date range across all sheets"""
        
        all_dates = []
        
        for sheet_name, df in self.sheets.items():
            date_col = self.metadata[sheet_name].get('date_column')
            
            if date_col and date_col in df.columns:
                try:
                    dates = pd.to_datetime(df[date_col], errors='coerce').dropna()
                    if len(dates) > 0:
                        all_dates.extend(dates.tolist())
                except:
                    continue
        
        if all_dates:
            min_date = min(all_dates)
            max_date = max(all_dates)
            
            return {
                'start': min_date.strftime('%Y-%m-%d'),
                'end': max_date.strftime('%Y-%m-%d'),
                'total_days': (max_date - min_date).days + 1,
                'min_date': min_date,
                'max_date': max_date
            }
        
        return {
            'start': 'N/A',
            'end': 'N/A',
            'total_days': 0,
            'min_date': None,
            'max_date': None
        }
    
    def get_sheet_summary(self, sheet_name: str) -> Dict:
        """Get detailed summary of a specific sheet"""
        
        if sheet_name not in self.sheets:
            return {'error': f'Sheet "{sheet_name}" not found'}
        
        df = self.sheets[sheet_name]
        metadata = self.metadata[sheet_name]
        
        return {
            'sheet': sheet_name,
            'rows': len(df),
            'columns': len(df.columns),
            'date_column': metadata['date_column'],
            'numeric_columns': metadata['numeric_columns'],
            'text_columns': metadata['text_columns'],
            'sample_data': df.head(3).to_dict('records')
        }
        """Get detailed summary of a specific sheet"""
        
        if sheet_name not in self.sheets:
            return {'error': f'Sheet "{sheet_name}" not found'}
        
        df = self.sheets[sheet_name]
        metadata = self.metadata[sheet_name]
        
        return {
            'sheet': sheet_name,
            'rows': len(df),
            'columns': len(df.columns),
            'date_column': metadata['date_column'],
            'numeric_columns': metadata['numeric_columns'],
            'text_columns': metadata['text_columns'],
            'sample_data': df.head(3).to_dict('records')
        }