import os
import json
import time
from typing import Dict, List, Any
from portia import Portia, example_tool_registry
from google import genai
from google.genai import types
import traceback

class HybridProfiler:
    """Hybrid profiler using both Portia AI (required for hackathon) and Google Gemini API"""
    
    def __init__(self):
        """Initialize both Portia and Gemini clients"""
        # Initialize Portia (REQUIRED for hackathon prizes!)
        try:
            # Try simple initialization without tools first
            self.portia = Portia()
        except Exception as e:
            raise Exception(f"Failed to initialize Portia SDK (required for hackathon): {str(e)}")
        
        # Initialize Gemini for enhanced analysis
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            try:
                self.gemini_client = genai.Client(api_key=api_key)
                self.has_gemini = True
            except Exception as e:
                print(f"Gemini initialization failed: {e}")
                self.has_gemini = False
        else:
            self.has_gemini = False
    
    def map_website_with_portia(self, url: str) -> Dict[str, Any]:
        """Use Portia AI to map website structure (required for hackathon compliance)"""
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
            - List of important page URLs (aim for 5-15 pages maximum)
            - Brief description of each page's purpose
            - Main categories/sections identified
            
            Format your response as JSON if possible for easier parsing.
            """
            
            result = self.portia.run(task)
            
            # Parse Portia's result to extract page information
            pages = self._parse_portia_mapping_result(str(result), url)
            
            return {
                "success": True,
                "pages": pages,
                "method": "Portia AI",
                "raw_result": str(result)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Portia website mapping failed: {str(e)}",
                "method": "Portia AI",
                "pages": []
            }
    
    def _parse_portia_mapping_result(self, result_text: str, base_url: str) -> List[Dict[str, Any]]:
        """Parse Portia's mapping result to extract page information"""
        pages = []
        
        # Try to extract URLs from Portia's response
        import re
        from urllib.parse import urljoin, urlparse
        
        # Look for URLs in the response
        url_pattern = r'https?://[^\s<>"{}|\\^`[\]]+[^\s<>"{}|\\^`[\].,;:!?)]'
        urls = re.findall(url_pattern, result_text)
        
        # Filter URLs to only include pages from the same domain
        base_domain = urlparse(base_url).netloc
        
        for url in urls:
            try:
                parsed = urlparse(url)
                if parsed.netloc == base_domain:
                    # Try to extract context around the URL for description
                    url_index = result_text.find(url)
                    context_start = max(0, url_index - 100)
                    context_end = min(len(result_text), url_index + len(url) + 100)
                    context = result_text[context_start:context_end]
                    
                    pages.append({
                        'url': url,
                        'title': self._extract_title_from_context(context, url),
                        'reason': 'Discovered by Portia AI navigation'
                    })
            except:
                continue
        
        # If no URLs found, create some basic pages to try
        if not pages:
            base_pages = [
                {'url': base_url, 'title': 'Home Page', 'reason': 'Base URL'},
                {'url': urljoin(base_url, '/docs/'), 'title': 'Documentation', 'reason': 'Common docs path'},
                {'url': urljoin(base_url, '/api/'), 'title': 'API Reference', 'reason': 'Common API path'},
                {'url': urljoin(base_url, '/guide/'), 'title': 'Guide', 'reason': 'Common guide path'},
            ]
            pages = base_pages[:4]  # Limit to prevent errors
        
        return pages[:10]  # Limit total pages
    
    def _extract_title_from_context(self, context: str, url: str) -> str:
        """Extract a reasonable title from context around a URL"""
        # Simple heuristic to find text that might be a title
        words = context.split()
        for i, word in enumerate(words):
            if url in word:
                # Look for title-like text before or after the URL
                start = max(0, i-5)
                end = min(len(words), i+5)
                surrounding = ' '.join(words[start:end])
                # Clean up the surrounding text
                cleaned = surrounding.replace(url, '').strip()
                if cleaned and len(cleaned) > 5:
                    return cleaned[:50] + ('...' if len(cleaned) > 50 else '')
        
        return url.split('/')[-1] or 'Page'
    
    def extract_content_with_portia(self, pages: List[Dict]) -> Dict[str, Any]:
        """Use Portia to extract content from discovered pages"""
        extracted_pages = []
        
        for page_info in pages[:5]:  # Limit to prevent timeout/quota issues
            try:
                url = page_info['url']
                
                extract_task = f"""
                Visit the page {url} and extract its main content. Focus on:
                
                1. The main text content and documentation
                2. Key topics and concepts covered
                3. Any code examples or technical details
                4. Important links or references
                
                Summarize what this page is about in 2-3 sentences, then provide the key content.
                Keep the response focused and concise.
                """
                
                result = self.portia.run(extract_task)
                
                extracted_pages.append({
                    'url': url,
                    'title': page_info.get('title', 'Unknown Page'),
                    'content': str(result),
                    'reason': page_info.get('reason', 'Discovered by Portia'),
                    'method': 'Portia AI'
                })
                
                # Small delay to be respectful
                time.sleep(1)
                
            except Exception as e:
                print(f"Failed to extract content from {page_info['url']}: {e}")
                continue
        
        return {
            'success': True,
            'pages': extracted_pages,
            'total_pages': len(extracted_pages),
            'method': 'Portia AI'
        }
    
    def enhance_with_gemini(self, extracted_pages: List[Dict]) -> Dict[str, Any]:
        """Use Gemini to enhance the analysis (bonus feature)"""
        if not self.has_gemini:
            return {
                'success': False,
                'error': 'Gemini API not available',
                'enhancement': None
            }
        
        try:
            # Combine all content for overall analysis
            all_content = []
            for page in extracted_pages:
                content_preview = page['content'][:800] + '...' if len(page['content']) > 800 else page['content']
                all_content.append(f"Page: {page['title']}\nContent: {content_preview}\n")
            
            combined_content = '\n'.join(all_content)
            
            # Enhanced analysis prompt
            analysis_prompt = f"""
            Analyze this documentation website content and provide insights:
            
            {combined_content}
            
            Provide:
            1. **Main Purpose**: What is this documentation about?
            2. **Key Topics**: List the main topics (5-8 areas)
            3. **Target Audience**: Who is this for?
            4. **Notable Features**: Standout capabilities mentioned
            5. **Learning Path**: Suggested order for beginners
            
            Keep it concise and well-structured.
            """
            
            response = self.gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=analysis_prompt
            )
            
            return {
                'success': True,
                'gemini_analysis': response.text if response.text else 'No analysis generated',
                'enhancement': 'Gemini AI Analysis'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Gemini enhancement failed: {str(e)}',
                'enhancement': None
            }
    
    def generate_full_report(self, url: str) -> Dict[str, Any]:
        """Generate comprehensive report using both Portia (required) and Gemini (enhancement)"""
        try:
            # Step 1: Use Portia for website mapping (REQUIRED for hackathon)
            mapping_result = self.map_website_with_portia(url)
            if not mapping_result['success']:
                return mapping_result
            
            # Step 2: Use Portia for content extraction (REQUIRED for hackathon)
            extraction_result = self.extract_content_with_portia(mapping_result['pages'])
            if not extraction_result['success']:
                return extraction_result
            
            # Step 3: Enhance with Gemini analysis (BONUS feature)
            gemini_result = self.enhance_with_gemini(extraction_result['pages'])
            
            # Combine results
            return {
                'success': True,
                'website_url': url,
                'pages_discovered': len(mapping_result['pages']),
                'pages_analyzed': extraction_result['total_pages'],
                
                # Portia results (required for hackathon)
                'portia_pages': extraction_result['pages'],
                'portia_mapping': mapping_result.get('raw_result', ''),
                
                # Gemini enhancement (bonus)
                'gemini_analysis': gemini_result.get('gemini_analysis') if gemini_result['success'] else None,
                'gemini_available': self.has_gemini,
                
                # Methods used
                'primary_method': 'Portia AI (hackathon compliant)',
                'enhancement_method': 'Google Gemini AI' if self.has_gemini else 'None',
                
                # Compliance
                'hackathon_compliant': True,
                'uses_portia': True
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Hybrid report generation failed: {str(e)}',
                'traceback': traceback.format_exc(),
                'hackathon_compliant': False
            }