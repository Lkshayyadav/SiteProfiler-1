import streamlit as st
import os
from urllib.parse import urlparse
import traceback
from portia_profiler import PortiaProfiler
from utils import validate_url, format_report

def main():
    st.title("📚 Docs Site Profiler — Map + Extract + Summarize")
    st.markdown("*Powered by Portia AI SDK*")
    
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
            profiler = PortiaProfiler()
        except Exception as e:
            st.error(f"❌ Failed to initialize Portia SDK: {str(e)}")
            st.info("Please check your API key configuration and try again.")
            return
        
        # Show processing status
        with st.container():
            st.markdown("---")
            st.subheader("📊 Analysis Report")
            
            # Progress tracking
            progress_container = st.container()
            report_container = st.container()
            
            with progress_container:
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                try:
                    # Step 1: Map website
                    status_text.text("🗺️ Mapping website structure...")
                    progress_bar.progress(20)
                    
                    mapping_result = profiler.map_website(url_input.strip())
                    
                    if not mapping_result["success"]:
                        st.error(f"❌ Website mapping failed: {mapping_result['error']}")
                        return
                    
                    # Step 2: Extract content
                    status_text.text("📄 Extracting content from pages...")
                    progress_bar.progress(50)
                    
                    extraction_result = profiler.extract_content(mapping_result["pages"])
                    
                    if not extraction_result["success"]:
                        st.error(f"❌ Content extraction failed: {extraction_result['error']}")
                        return
                    
                    # Step 3: Generate summaries
                    status_text.text("📝 Generating summaries...")
                    progress_bar.progress(80)
                    
                    summary_result = profiler.summarize_content(
                        url_input.strip(),
                        extraction_result["content"]
                    )
                    
                    if not summary_result["success"]:
                        st.error(f"❌ Summarization failed: {summary_result['error']}")
                        return
                    
                    # Complete
                    status_text.text("✅ Analysis complete!")
                    progress_bar.progress(100)
                    
                    # Clear progress after a moment
                    import time
                    time.sleep(1)
                    progress_container.empty()
                    
                except Exception as e:
                    st.error(f"❌ An unexpected error occurred: {str(e)}")
                    with st.expander("Error Details"):
                        st.code(traceback.format_exc())
                    return
            
            # Display results
            with report_container:
                display_report(summary_result["report"], url_input.strip())

def check_api_keys():
    """Check for available API keys and determine provider"""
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
        st.metric("📄 Total Pages", report.get("total_pages", 0))
    with col2:
        st.metric("🏷️ Main Topics", report.get("main_topics_count", 0))
    with col3:
        st.metric("📊 Analysis Status", "Complete" if report.get("success") else "Partial")
    
    # Website overview
    if "website_summary" in report:
        st.markdown("#### 🌐 Website Overview")
        st.write(report["website_summary"])
    
    # Main topics
    if "main_topics" in report and report["main_topics"]:
        st.markdown("#### 🏷️ Main Topics Identified")
        for i, topic in enumerate(report["main_topics"], 1):
            st.write(f"{i}. {topic}")
    
    # Page summaries
    if "page_summaries" in report and report["page_summaries"]:
        st.markdown("#### 📚 Individual Page Summaries")
        
        for page in report["page_summaries"]:
            with st.expander(f"📄 {page.get('title', 'Untitled Page')}"):
                st.markdown(f"**URL:** {page.get('url', 'N/A')}")
                if page.get("topics"):
                    st.markdown("**Key Topics:**")
                    for topic in page["topics"]:
                        st.write(f"• {topic}")
                if page.get("summary"):
                    st.markdown("**Summary:**")
                    st.write(page["summary"])
    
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
