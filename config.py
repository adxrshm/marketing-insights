"""
Configuration for Marketing Insights System
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class Config:
    """System configuration"""
    
    # ==================== PATHS ====================
    BASE_DIR = Path(__file__).parent
    DATA_DIR = BASE_DIR / 'data'
    REPORTS_DIR = BASE_DIR / 'reports'
    
    # Excel file with marketing data
    EXCEL_PATH = str(DATA_DIR / 'apr.xlsx')
    
    # ==================== API KEYS ====================
    # OpenAI API key - ONLY use environment variable
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY') 
    
    # ==================== BRAND ====================
    BRAND_NAME = 'Caprese Bags'
    
    # ==================== SLACK ====================
    SLACK_WEBHOOK = os.getenv('SLACK_WEBHOOK_URL', None)
    
    # ==================== AI SETTINGS ====================
    AI_MODEL = 'gpt-4o-mini'  # Good choice - cheaper than gpt-4o
    AI_TEMPERATURE = 0.2
    AI_MAX_TOKENS = 3000
    MAX_ITERATIONS = 15
    
    # ==================== DATA SETTINGS ====================
    DATA_LIMIT = 10000
    DATE_LOOKBACK_DAYS = 90
    
    # ==================== VALIDATION ====================
    @classmethod
    def validate(cls):
        """Validate configuration"""
        errors = []
        
        # Check API key
        if not cls.OPENAI_API_KEY:
            errors.append("❌ OPENAI_API_KEY not set. Please set environment variable.")
            errors.append("   Example: export OPENAI_API_KEY='your-key-here'")
        
        # Check Excel file
        if not os.path.exists(cls.EXCEL_PATH):
            errors.append(f"❌ Excel file not found: {cls.EXCEL_PATH}")
        
        # Create reports directory
        cls.REPORTS_DIR.mkdir(exist_ok=True)
        
        if errors:
            print("\n⚠️  Configuration Errors:")
            for error in errors:
                print(f"   {error}")
            print()
            return False
        
        return True
    
    @classmethod
    def print_config(cls):
        """Print current configuration"""
        print("\n📋 Configuration:")
        print(f"   Excel Path: {cls.EXCEL_PATH}")
        print(f"   Brand Name: {cls.BRAND_NAME}")
        print(f"   AI Model: {cls.AI_MODEL}")
        print(f"   API Key: {'✅ Set' if cls.OPENAI_API_KEY else '❌ Not Set'}")
        print(f"   Slack: {'✅ Enabled' if cls.SLACK_WEBHOOK else '❌ Disabled'}")
        print(f"   Reports Dir: {cls.REPORTS_DIR}")
        print()