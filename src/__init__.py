"""
Marketing Insights System - Core Package.
Import key classes for easy access.
"""
from .data_loader import DataLoader
from .ai_tools import AIMarketingTools
from .ai_agent import AIInsightsAgent
from .reporters.slack_reporter import SlackReporter

__version__ = '1.0.0'
__all__ = ['DataLoader', 'AIMarketingTools', 'AIInsightsAgent', 'SlackReporter']