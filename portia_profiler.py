import os
from typing import Dict, List, Any
from portia import Portia, default_config, Config, LLMProvider
import json
import traceback

class PortiaProfiler:
    """Main class for website profiling using Portia SDK"""
    
    def __init__(self):
        """Initialize Portia SDK with available configuration"""
        try:
            # Check which provider to use
            if os.getenv("GOOGLE_API_KEY"):
                # Configure for Google Gemini with correct model name
                config = default_config(
                    llm_provider="google",
                    default_model="gemini-1.5-flash"
                )
            else:
                # Use default configuration which auto-detects API keys
                config = default_config()
            
            # Initialize Portia with the configuration
            self.portia = Portia(config=config)
            
        except Exception as e:
            raise Exception(f"Failed to initialize Portia SDK: {str(e)}")
    
    def _get_available_provider(self) -> str:
        """Determine which LLM provider to use based on available API keys"""
        # Prioritize Google (Gemini) as requested by user
        if os.getenv("GOOGLE_API_KEY"):
            return "google"
        
        providers = {
            "ANTHROPIC_API_KEY": "anthropic", 
            "MISTRAL_API_KEY": "mistral",
            "OPENAI_API_KEY": "openai"
        }
        
        for key, provider in providers.items():
            if os.getenv(key):
                return provider
                
        raise Exception("No valid API key found. Please set one of: GOOGLE_API_KEY, ANTHROPIC_API_KEY, MISTRAL_API_KEY, or OPENAI_API_KEY")
    
    def map_website(self, url: str) -> Dict[str, Any]:
        """Map the website structure and discover important pages"""
        try:
            task = f"""
            Visit the website {url} and map its structure. I need you to:
            
            1. Explore the main navigation and find all important documentation pages
            2. Look for sitemap, navigation menus, and directory structures
            3. Identify key sections like API docs, tutorials, guides, etc.
            4. Return a list of the most important pages to analyze
            
            Focus on documentation content, tutorials, guides, and API references.
            Avoid generic pages like privacy policy, terms of service, contact pages.
            
            Return your findings as a structured response with:
            - List of important page URLs
            - Brief description of each page's purpose
            - Main categories/sections identified
            
            Aim for 5-15 of the most important pages maximum.
            """
            
            result = self.portia.run(task)
            
            # Parse the result to extract page information
            pages = self._parse_mapping_result(result, url)
            
            return {
                "success": True,
                "pages": pages,
                "raw_result": str(result)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Website mapping failed: {str(e)}",
                "pages": []
            }
    
    def extract_content(self, pages: List[Dict[str, str]]) -> Dict[str, Any]:
        """Extract main content from discovered pages"""
        try:
            if not pages:
                return {
                    "success": False,
                    "error": "No pages to extract content from",
                    "content": []
                }
            
            extracted_content = []
            
            for page in pages:
                try:
                    task = f"""
                    Visit the page {page['url']} and extract its main content. I need you to:
                    
                    1. Extract the main text content, ignoring navigation, headers, footers
                    2. Identify the page title and main headings
                    3. Extract key topics and concepts discussed
                    4. Get any code examples or technical details if present
                    
                    Focus on the actual documentation content, not the page structure.
                    Return the extracted information in a structured format.
                    """
                    
                    result = self.portia.run(task)
                    
                    content = {
                        "url": page["url"],
                        "title": page.get("title", "Unknown"),
                        "description": page.get("description", ""),
                        "extracted_content": str(result),
                        "success": True
                    }
                    
                    extracted_content.append(content)
                    
                except Exception as e:
                    # Continue with other pages even if one fails
                    extracted_content.append({
                        "url": page["url"],
                        "title": page.get("title", "Unknown"),
                        "description": page.get("description", ""),
                        "extracted_content": "",
                        "success": False,
                        "error": str(e)
                    })
                    continue
            
            return {
                "success": True,
                "content": extracted_content
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Content extraction failed: {str(e)}",
                "content": []
            }
    
    def summarize_content(self, website_url: str, content: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate summaries for individual pages and overall website"""
        try:
            if not content:
                return {
                    "success": False,
                    "error": "No content to summarize",
                    "report": {}
                }
            
            # Filter successful content extractions
            valid_content = [c for c in content if c.get("success", False)]
            
            if not valid_content:
                return {
                    "success": False,
                    "error": "No valid content could be extracted from any pages",
                    "report": {}
                }
            
            # Generate individual page summaries
            page_summaries = []
            all_topics = []
            
            for content_item in valid_content:
                try:
                    summary_task = f"""
                    Analyze the following content from {content_item['url']} and provide:
                    
                    1. A concise summary of what this page covers (2-3 sentences)
                    2. Key topics and concepts mentioned (list format)
                    3. Main headings or sections identified
                    
                    Content to analyze:
                    {content_item['extracted_content'][:4000]}  # Limit to avoid token limits
                    
                    Provide structured output focusing on documentation aspects.
                    """
                    
                    summary_result = self.portia.run(summary_task)
                    
                    page_summary = self._parse_page_summary(content_item, str(summary_result))
                    page_summaries.append(page_summary)
                    
                    # Collect topics for overall analysis
                    all_topics.extend(page_summary.get("topics", []))
                    
                except Exception as e:
                    # Continue with other pages
                    page_summaries.append({
                        "url": content_item["url"],
                        "title": content_item["title"],
                        "summary": f"Summary generation failed: {str(e)}",
                        "topics": [],
                        "success": False
                    })
                    continue
            
            # Generate overall website summary
            overall_summary = self._generate_website_summary(website_url, page_summaries, all_topics)
            
            # Create final report
            report = {
                "success": True,
                "website_url": website_url,
                "total_pages": len(page_summaries),
                "successful_pages": len([p for p in page_summaries if p.get("success", False)]),
                "website_summary": overall_summary,
                "main_topics": list(set(all_topics))[:10],  # Top 10 unique topics
                "main_topics_count": len(set(all_topics)),
                "page_summaries": page_summaries
            }
            
            return {
                "success": True,
                "report": report
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Summarization failed: {str(e)}",
                "report": {}
            }
    
    def _parse_mapping_result(self, result, base_url: str) -> List[Dict[str, str]]:
        """Parse the mapping result to extract page information"""
        try:
            # Extract pages from the result text
            result_text = str(result)
            pages = []
            
            # Simple parsing - look for URLs in the response
            import re
            url_pattern = r'https?://[^\s<>\'"]*'
            found_urls = re.findall(url_pattern, result_text)
            
            # Add the base URL if not already included
            if base_url not in found_urls:
                pages.append({
                    "url": base_url,
                    "title": "Homepage",
                    "description": "Main page of the website"
                })
            
            # Process found URLs
            for url in found_urls[:15]:  # Limit to 15 pages
                if url and url != base_url:
                    pages.append({
                        "url": url,
                        "title": f"Page: {url.split('/')[-1]}",
                        "description": "Discovered documentation page"
                    })
            
            # If no URLs found, at least return the base URL
            if not pages:
                pages.append({
                    "url": base_url,
                    "title": "Homepage",
                    "description": "Main page of the website"
                })
            
            return pages[:10]  # Limit to 10 pages for processing efficiency
            
        except Exception:
            # Fallback to just the base URL
            return [{
                "url": base_url,
                "title": "Homepage", 
                "description": "Main page of the website"
            }]
    
    def _parse_page_summary(self, content_item: Dict[str, Any], summary_result: str) -> Dict[str, Any]:
        """Parse individual page summary results"""
        try:
            # Extract summary and topics from the result
            lines = summary_result.split('\n')
            summary_text = ""
            topics = []
            
            current_section = None
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                # Look for topic lists
                if line.startswith('•') or line.startswith('-') or line.startswith('*'):
                    topic = line.lstrip('•-* ').strip()
                    if topic:
                        topics.append(topic)
                elif any(keyword in line.lower() for keyword in ['summary:', 'overview:', 'covers:']):
                    current_section = 'summary'
                elif current_section == 'summary' and len(line) > 20:
                    summary_text = line
                    current_section = None
            
            # If no structured summary found, use first meaningful sentence
            if not summary_text:
                sentences = [s.strip() for s in summary_result.split('.') if len(s.strip()) > 30]
                summary_text = sentences[0] + '.' if sentences else "Content analysis completed."
            
            return {
                "url": content_item["url"],
                "title": content_item["title"],
                "summary": summary_text[:500],  # Limit length
                "topics": topics[:8],  # Limit topics
                "success": True
            }
            
        except Exception:
            return {
                "url": content_item["url"],
                "title": content_item["title"],
                "summary": "Summary extraction failed, but content was processed.",
                "topics": [],
                "success": False
            }
    
    def _generate_website_summary(self, website_url: str, page_summaries: List[Dict], all_topics: List[str]) -> str:
        """Generate an overall website summary"""
        try:
            # Create a comprehensive overview task
            topics_text = ", ".join(list(set(all_topics))[:15])  # Top 15 unique topics
            
            summary_task = f"""
            Based on the analysis of {len(page_summaries)} pages from {website_url}, create a comprehensive summary.
            
            Key topics identified across the site: {topics_text}
            
            Number of pages analyzed: {len(page_summaries)}
            
            Please provide:
            1. What type of documentation or content this website contains
            2. The main purpose and target audience
            3. Key areas of focus and expertise
            4. Overall assessment of the documentation quality and coverage
            
            Keep the summary informative but concise (3-4 sentences).
            """
            
            result = self.portia.run(summary_task)
            summary = str(result)
            
            # Clean up the summary
            if len(summary) > 800:
                sentences = summary.split('.')
                summary = '. '.join(sentences[:4]) + '.'
            
            return summary
            
        except Exception:
            return f"This website contains documentation across {len(page_summaries)} pages, covering topics related to {', '.join(list(set(all_topics))[:5])}. The analysis provides insights into the site's structure and content organization."
