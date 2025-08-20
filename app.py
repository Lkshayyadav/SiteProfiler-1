import streamlit as st
import os
from urllib.parse import urlparse
import traceback
from gemini_profiler import GeminiProfiler
from utils import validate_url, format_report

def main():
    st.title("📚 Docs Site Profiler — Map + Extract + Summarize")
    st.markdown("*Powered by Google Gemini API*")
    
    # Check for required API keys
    api_key_status = check_api_keys()
    if not api_key_status["has_keys"]:
        st.error("⚠️ Missing Required API Keys")
        st.markdown("Please set one of the following environment variables:")
        st.code("\n".join(api_key_status["missing_keys"]))
        st.info("💡 This application requires an LLM API key to function. Please add your API key to the environment variables and restart the application.")
        return
    
    st.success(f"✅ Using {api_key_status['provider']} as LLM provider")
    
    # Main interface
    st.markdown("---")
    st.subheader("🌐 Website Analysis")
    
    # URL input
    url_input = st.text_input(
        "Enter Documentation or Blog Website URL:",
        placeholder="https://docs.example.com",
        help="Enter the main URL of the documentation site you want to analyze"
    )
    
    # Generate report button
    generate_btn = st.button(
        "🔍 Generate Report", 
        type="primary",
        disabled=not url_input.strip()
    )
    
    if generate_btn and url_input.strip():
        # Validate URL
        if not validate_url(url_input.strip()):
            st.error("❌ Invalid URL format. Please enter a valid URL starting with http:// or https://")
            return
        
        # Initialize profiler
        try:
            profiler = GeminiProfiler()
        except Exception as e:
            st.error(f"❌ Failed to initialize Gemini API: {str(e)}")
            st.info("Please check your GOOGLE_API_KEY configuration and try again.")
            return
        
        # Show processing status
        with st.container():
            st.markdown("---")
            st.subheader("📊 Analysis Report")
            
            # Progress tracking
            progress_container = st.container()
            report_container = st.container()
            
            with progress_container:
                # Enhanced progress tracking
                st.markdown("### 🔄 Analysis Progress")
                
                # Main progress bar
                main_progress = st.progress(0)
                
                # Status display
                col1, col2 = st.columns([3, 1])
                with col1:
                    current_task = st.empty()
                with col2:
                    progress_text = st.empty()
                
                # Detailed steps
                step_details = st.empty()
                
                # Time tracking
                import time
                start_time = time.time()
                
                try:
                    # Step 1: Initialize and validate
                    current_task.text("🔍 Initializing website analysis...")
                    progress_text.text("0% Complete")
                    main_progress.progress(5)
                    
                    with step_details.container():
                        st.write("**Current Step:** Setting up web scraping tools")
                        st.write("**What's happening:** Preparing to visit the website")
                        st.write("**Steps remaining:** 6 steps left")
                    
                    time.sleep(0.5)
                    
                    # Step 2: Map website structure
                    current_task.text("🗺️ Mapping website structure and navigation...")
                    progress_text.text("15% Complete")
                    main_progress.progress(15)
                    
                    with step_details.container():
                        st.write("**Current Step:** Discovering important pages")
                        st.write("**What's happening:** Analyzing navigation menus and site structure")
                        st.write("**Steps remaining:** 5 steps left")
                    
                    # Call the mapping function
                    mapping_result = profiler.map_website(url_input.strip())
                    
                    if not mapping_result["success"]:
                        st.error(f"❌ Website mapping failed: {mapping_result['error']}")
                        return
                    
                    # Step 3: Analyze discovered pages
                    current_task.text("📋 Analyzing discovered pages...")
                    progress_text.text("35% Complete")
                    main_progress.progress(35)
                    
                    pages_found = len(mapping_result.get('pages', []))
                    
                    with step_details.container():
                        st.write(f"**Current Step:** Found {pages_found} important pages to analyze")
                        st.write("**What's happening:** Identifying key documentation sections")
                        st.write("**Steps remaining:** 4 steps left")
                    
                    time.sleep(0.5)
                    
                    # Step 4: Extract content
                    current_task.text("📄 Extracting content from pages...")
                    progress_text.text("55% Complete")
                    main_progress.progress(55)
                    
                    with step_details.container():
                        st.write("**Current Step:** Downloading and processing page content")
                        st.write("**What's happening:** Extracting text and key information")
                        st.write("**Steps remaining:** 3 steps left")
                    
                    extraction_result = profiler.extract_content(mapping_result["pages"])
                    
                    if not extraction_result["success"]:
                        st.error(f"❌ Content extraction failed: {extraction_result['error']}")
                        return
                    
                    # Step 5: AI Analysis
                    current_task.text("🤖 Running AI analysis with Google Gemini...")
                    progress_text.text("75% Complete")
                    main_progress.progress(75)
                    
                    pages_analyzed = len(extraction_result.get('pages', []))
                    
                    with step_details.container():
                        st.write(f"**Current Step:** AI analyzing {pages_analyzed} pages of content")
                        st.write("**What's happening:** Gemini generating summaries and insights")
                        st.write("**Steps remaining:** 2 steps left")
                    
                    summary_result = profiler.summarize_content(extraction_result["pages"])
                    
                    if not summary_result["success"]:
                        st.error(f"❌ AI analysis failed: {summary_result['error']}")
                        return
                    
                    # Step 6: Compiling results
                    current_task.text("📊 Compiling comprehensive report...")
                    progress_text.text("90% Complete")
                    main_progress.progress(90)
                    
                    with step_details.container():
                        st.write("**Current Step:** Organizing results into final report")
                        st.write("**What's happening:** Formatting analysis and summaries")
                        st.write("**Steps remaining:** 1 step left")
                    
                    # Combine results
                    full_report = {
                        'success': True,
                        'website_url': url_input.strip(),
                        'main_title': mapping_result.get('main_page_title', 'Unknown'),
                        'pages_discovered': len(mapping_result['pages']),
                        'pages_analyzed': summary_result['total_pages_analyzed'],
                        'overall_analysis': summary_result['overall_analysis'],
                        'page_summaries': summary_result['page_summaries'],
                        'important_pages': mapping_result['pages']
                    }
                    
                    time.sleep(0.5)
                    
                    # Step 7: Complete
                    current_task.text("✅ Analysis complete!")
                    progress_text.text("100% Complete")
                    main_progress.progress(100)
                    
                    end_time = time.time()
                    analysis_time = round(end_time - start_time, 1)
                    
                    with step_details.container():
                        st.success(f"**✅ Analysis Complete!** Finished in {analysis_time} seconds")
                        st.write(f"**Final Results:** Analyzed {pages_analyzed} pages with AI insights")
                        st.write("**Status:** Ready to view comprehensive report below")
                    
                    time.sleep(2)
                    progress_container.empty()
                    
                except Exception as e:
                    st.error(f"❌ An unexpected error occurred: {str(e)}")
                    with st.expander("Error Details"):
                        st.code(traceback.format_exc())
                    return
            
            # Display results
            with report_container:
                display_report(full_report, url_input.strip())

def check_api_keys():
    """Check for available API keys and determine provider"""
    # Check for Google API key
    if os.getenv("GOOGLE_API_KEY"):
        return {
            "has_keys": True,
            "provider": "Google Gemini",
            "missing_keys": []
        }
    
    return {
        "has_keys": False,
        "provider": None,
        "missing_keys": ["GOOGLE_API_KEY"]
    }

def old_check_api_keys():
    """Old check for available API keys and determine provider"""
    providers = {
        "OPENAI_API_KEY": "OpenAI",
        "ANTHROPIC_API_KEY": "Anthropic",
        "MISTRAL_API_KEY": "Mistral",
        "GOOGLE_API_KEY": "Google GenAI"
    }
    
    available_providers = []
    missing_keys = []
    
    for key, provider in providers.items():
        if os.getenv(key):
            available_providers.append(provider)
        else:
            missing_keys.append(f"export {key}='your-{provider.lower().replace(' ', '-')}-api-key'")
    
    return {
        "has_keys": len(available_providers) > 0,
        "provider": available_providers[0] if available_providers else None,
        "missing_keys": missing_keys
    }

def display_report(report, url):
    """Display the generated report"""
    st.markdown("### 📋 Website Analysis Summary")
    
    # Overview metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("📄 Pages Discovered", report.get("pages_discovered", 0))
    with col2:
        st.metric("📊 Pages Analyzed", report.get("pages_analyzed", 0))
    with col3:
        st.metric("🎯 Analysis Status", "Complete" if report.get("success") else "Partial")
    
    # Website title
    if report.get("main_title"):
        st.markdown(f"#### 📚 {report['main_title']}")
        st.markdown(f"**URL:** {report.get('website_url', url)}")
    
    # Overall analysis
    if "overall_analysis" in report and report["overall_analysis"]:
        st.markdown("#### 🔍 Overall Analysis")
        st.write(report["overall_analysis"])
    
    # Page summaries
    if "page_summaries" in report and report["page_summaries"]:
        st.markdown("#### 📚 Individual Page Summaries")
        
        for page in report["page_summaries"]:
            with st.expander(f"📄 {page.get('title', 'Untitled Page')}"):
                st.markdown(f"**URL:** {page.get('url', 'N/A')}")
                if page.get("summary"):
                    st.markdown("**Summary:**")
                    st.write(page["summary"])
    
    # Important pages discovered
    if "important_pages" in report and report["important_pages"]:
        st.markdown("#### 🗂️ Important Pages Discovered")
        
        for page in report["important_pages"]:
            with st.expander(f"🔗 {page.get('title', 'Untitled Page')}"):
                st.markdown(f"**URL:** {page.get('url', 'N/A')}")
                if page.get("reason"):
                    st.markdown(f"**Discovery Method:** {page['reason']}")
    
    # Export options
    st.markdown("---")
    st.markdown("#### 📤 Export Options")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📄 Export as Markdown"):
            markdown_content = format_report(report, url, "markdown")
            st.download_button(
                "Download Markdown Report",
                markdown_content,
                f"site-analysis-{urlparse(url).netloc}.md",
                "text/markdown"
            )
    
    with col2:
        if st.button("📋 Copy Report Summary"):
            summary_text = format_report(report, url, "text")
            st.code(summary_text)
            st.info("Report summary displayed above - copy manually")

if __name__ == "__main__":
    main()
