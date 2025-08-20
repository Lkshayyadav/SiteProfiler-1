import os
import json
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from google import genai
from google.genai import types
from typing import Dict, List, Any
import time
import traceback

class GeminiProfiler:
    """Website profiler using direct web scraping and Google Gemini API"""
    
    def __init__(self):
        """Initialize with Gemini client"""
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise Exception("GOOGLE_API_KEY environment variable is required")
        
        self.client = genai.Client(api_key=api_key)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def _get_page_content(self, url: str) -> Dict[str, Any]:
        """Fetch and parse a web page"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract text content
            for script in soup(["script", "style"]):
                script.extract()
            
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            # Get title
            title = soup.title.string if soup.title else url
            
            # Find navigation links
            nav_links = []
            nav_elements = soup.find_all(['nav', 'ul', 'ol'])
            for nav in nav_elements:
                if nav:
                    links = nav.find_all('a', href=True)
                    for link in links:
                        if link and link.get('href'):
                            href = urljoin(url, str(link.get('href')))
                            link_text = link.get_text(strip=True)
                            if link_text and href:
                                nav_links.append({'text': link_text, 'url': href})
            
            return {
                'url': url,
                'title': title,
                'content': text[:5000],  # Limit content for analysis
                'nav_links': nav_links[:20],  # Limit nav links
                'success': True
            }
            
        except Exception as e:
            return {
                'url': url,
                'error': str(e),
                'success': False
            }
    
    def map_website(self, base_url: str) -> Dict[str, Any]:
        """Map the website structure and discover important pages"""
        try:
            # Get the main page content
            main_page = self._get_page_content(base_url)
            if not main_page['success']:
                return {
                    'success': False,
                    'error': f"Failed to fetch main page: {main_page.get('error', 'Unknown error')}",
                    'pages': []
                }
            
            # Extract domain for filtering
            domain = urlparse(base_url).netloc
            
            # Collect all navigation links from the main page
            all_links = main_page['nav_links']
            
            # Try to find sitemap or common documentation patterns
            sitemap_urls = [
                urljoin(base_url, '/sitemap.xml'),
                urljoin(base_url, '/docs/'),
                urljoin(base_url, '/documentation/'),
                urljoin(base_url, '/api/'),
                urljoin(base_url, '/guide/'),
                urljoin(base_url, '/tutorial/'),
            ]
            
            for sitemap_url in sitemap_urls:
                sitemap_page = self._get_page_content(sitemap_url)
                if sitemap_page['success']:
                    all_links.extend(sitemap_page['nav_links'])
            
            # Filter and deduplicate links
            important_pages = []
            seen_urls = set()
            
            # Keywords that indicate important documentation pages
            important_keywords = [
                'doc', 'guide', 'tutorial', 'api', 'reference', 'getting', 'started',
                'install', 'setup', 'quickstart', 'example', 'usage', 'manual',
                'specification', 'overview', 'introduction'
            ]
            
            for link in all_links:
                url = link['url']
                text = link['text'].lower()
                
                # Skip external links, anchors, and duplicates
                if (urlparse(url).netloc != domain or 
                    url in seen_urls or 
                    '#' in url.split('/')[-1]):
                    continue
                
                # Check if this looks like an important documentation page
                is_important = any(keyword in text or keyword in url.lower() 
                                 for keyword in important_keywords)
                
                if is_important:
                    important_pages.append({
                        'url': url,
                        'title': link['text'],
                        'reason': f"Found via navigation: {text}"
                    })
                    seen_urls.add(url)
                
                # Limit to prevent overwhelming the system
                if len(important_pages) >= 10:
                    break
            
            # If we didn't find many pages, include some top-level pages
            if len(important_pages) < 5:
                for link in all_links[:10]:
                    url = link['url']
                    if (urlparse(url).netloc == domain and 
                        url not in seen_urls and 
                        len(url.split('/')) <= 5):  # Not too deep
                        important_pages.append({
                            'url': url,
                            'title': link['text'],
                            'reason': "Top-level page"
                        })
                        seen_urls.add(url)
            
            return {
                'success': True,
                'pages': important_pages,
                'main_page_title': main_page['title']
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"Website mapping failed: {str(e)}",
                'pages': []
            }
    
    def extract_content(self, pages: List[Dict]) -> Dict[str, Any]:
        """Extract content from the discovered pages"""
        extracted_pages = []
        
        for page_info in pages[:8]:  # Limit to prevent API quota issues
            try:
                url = page_info['url']
                content = self._get_page_content(url)
                
                if content['success']:
                    extracted_pages.append({
                        'url': url,
                        'title': content['title'],
                        'content': content['content'],
                        'reason': page_info.get('reason', 'Discovered page')
                    })
                    
                # Small delay to be respectful
                time.sleep(0.5)
                
            except Exception as e:
                print(f"Failed to extract content from {page_info['url']}: {e}")
                continue
        
        return {
            'success': True,
            'pages': extracted_pages,
            'total_pages': len(extracted_pages)
        }
    
    def summarize_content(self, extracted_pages: List[Dict]) -> Dict[str, Any]:
        """Use Gemini to summarize and analyze the extracted content"""
        try:
            # Prepare content for analysis
            all_content = []
            for page in extracted_pages:
                all_content.append(f"Page: {page['title']}\nURL: {page['url']}\nContent: {page['content'][:1000]}...\n\n")
            
            combined_content = '\n'.join(all_content)
            
            # Create analysis prompt
            analysis_prompt = f"""
            Please analyze this documentation website content and provide a comprehensive summary.
            
            Content from {len(extracted_pages)} pages:
            {combined_content}
            
            Please provide:
            1. **Main Purpose**: What is this documentation about?
            2. **Key Topics**: What are the main topics covered? (list 5-8 key areas)
            3. **Structure Overview**: How is the documentation organized?
            4. **Target Audience**: Who is this documentation for?
            5. **Notable Features**: Any standout features, tools, or capabilities mentioned?
            6. **Getting Started**: What are the main entry points or first steps mentioned?
            
            Format your response in clear sections with headers. Be concise but comprehensive.
            """
            
            # Call Gemini API
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=analysis_prompt
            )
            
            if not response.text:
                return {
                    'success': False,
                    'error': 'No response from Gemini API'
                }
            
            # Generate individual page summaries
            page_summaries = []
            for page in extracted_pages[:5]:  # Limit to prevent quota issues
                try:
                    page_prompt = f"""
                    Summarize this documentation page in 2-3 sentences:
                    
                    Title: {page['title']}
                    Content: {page['content'][:2000]}
                    
                    Focus on what this page teaches or explains.
                    """
                    
                    page_response = self.client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=page_prompt
                    )
                    
                    if page_response.text:
                        page_summaries.append({
                            'title': page['title'],
                            'url': page['url'],
                            'summary': page_response.text.strip()
                        })
                    
                    time.sleep(0.5)  # Rate limiting
                    
                except Exception as e:
                    print(f"Failed to summarize page {page['title']}: {e}")
                    continue
            
            return {
                'success': True,
                'overall_analysis': response.text,
                'page_summaries': page_summaries,
                'total_pages_analyzed': len(extracted_pages)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Content summarization failed: {str(e)}'
            }
    
    def generate_full_report(self, url: str) -> Dict[str, Any]:
        """Generate a complete website analysis report"""
        try:
            # Step 1: Map the website
            mapping_result = self.map_website(url)
            if not mapping_result['success']:
                return mapping_result
            
            # Step 2: Extract content from important pages
            extraction_result = self.extract_content(mapping_result['pages'])
            if not extraction_result['success']:
                return extraction_result
            
            # Step 3: Summarize and analyze content
            summary_result = self.summarize_content(extraction_result['pages'])
            if not summary_result['success']:
                return summary_result
            
            # Combine all results
            return {
                'success': True,
                'website_url': url,
                'main_title': mapping_result.get('main_page_title', 'Unknown'),
                'pages_discovered': len(mapping_result['pages']),
                'pages_analyzed': summary_result['total_pages_analyzed'],
                'overall_analysis': summary_result['overall_analysis'],
                'page_summaries': summary_result['page_summaries'],
                'important_pages': mapping_result['pages']
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Full report generation failed: {str(e)}',
                'traceback': traceback.format_exc()
            }