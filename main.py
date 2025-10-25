"""
Entry point for the Marketing Insights System.
Runs CLI menu to trigger AI-powered analysis.
"""
from datetime import datetime
from config import Config
from system import InsightsAlertsSystem


def main():
    """Main execution"""
    
    # Load configuration
    config = Config()
    
    # Validate config before starting
    if not config.validate():
        print("\n⚠️  Please fix configuration errors before continuing.")
        return
    
    try:
        # Initialize system
        system = InsightsAlertsSystem(
            excel_path=config.EXCEL_PATH,
            openai_api_key=config.OPENAI_API_KEY,
            brand_name=config.BRAND_NAME,
            slack_webhook=config.SLACK_WEBHOOK
        )
    except Exception as e:
        print(f"\n❌ System initialization failed: {e}")
        return
    
    # Main menu loop
    while True:
        print("\n" + "="*70)
        print(f"🎯 {config.BRAND_NAME.upper()} - INSIGHTS & ALERTS")
        print("="*70)
        print("\n📋 MENU")
        print("━" * 70)
        print("1. Run Daily Analysis (AI-powered)")
        print("2. Run Analysis for Specific Date")
        print("3. View Available Data Range")
        print("4. Exit")
        print("━" * 70)
        
        choice = input("\nSelect (1-4): ").strip()
        
        if choice == '1':
            # Run for yesterday
            print("\n🚀 Running daily analysis for yesterday...")
            try:
                system.run_daily_analysis()
            except Exception as e:
                print(f"\n❌ Analysis failed: {e}")
            
        elif choice == '2':
            # Specific date
            date_input = input("\nEnter date (YYYY-MM-DD): ").strip()
            
            if not date_input:
                print("❌ Date required")
                continue
            
            # Validate date format
            try:
                datetime.strptime(date_input, '%Y-%m-%d')
            except ValueError:
                print("❌ Invalid date format. Use YYYY-MM-DD")
                continue
            
            print(f"\n🚀 Running analysis for {date_input}...")
            try:
                system.run_daily_analysis(date=date_input)
            except Exception as e:
                print(f"\n❌ Analysis failed: {e}")
        
        elif choice == '3':
            # Show data summary
            print("\n📊 Data Summary:")
            print("━" * 70)
            summary = system.get_data_summary()
            
            print(f"Brand: {summary['brand']}")
            print(f"Sheets: {', '.join(summary['sheets'])}")
            print(f"Date Range: {summary['date_range']['start']} to {summary['date_range']['end']}")
            print(f"Total Days: {summary['date_range']['total_days']}")
            
            print(f"\n📋 Sheet Details:")
            for sheet_name, meta in summary['metadata'].items():
                print(f"\n  {sheet_name}:")
                print(f"    Rows: {meta['rows']:,}")
                print(f"    Columns: {len(meta['columns'])}")
                print(f"    Date Column: {meta['date_column'] or 'None detected'}")
                print(f"    Numeric Columns: {len(meta['numeric_columns'])}")
        
        elif choice == '4':
            print("\n" + "="*70)
            print("👋 GOODBYE!")
            print(f"📁 Reports saved in: {Config.REPORTS_DIR}")
            print("="*70 + "\n")
            break
        
        else:
            print("❌ Invalid option. Please select 1-4.")


if __name__ == "__main__":
    main()