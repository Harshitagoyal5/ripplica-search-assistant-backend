# web_scraper.py
import asyncio
from playwright.async_api import async_playwright, Browser, BrowserContext
from bs4 import BeautifulSoup
import requests
from typing import List, Dict, Any
import time
import os

class WebScraper:
    def __init__(self):
        self.browser: Browser = None
        self.context: BrowserContext = None
        self.playwright = None
        
    async def initialize(self):
        """Initialize Playwright browser"""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=True)
            self.context = await self.browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            print("Browser initialized successfully")
        except Exception as e:
            print(f"Browser initialization failed: {e}")
    
    async def cleanup(self):
        """Cleanup browser resources"""
        try:
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
        except Exception as e:
            print(f"Cleanup error: {e}")
    
    async def search_and_scrape(self, query: str) -> Dict[str, Any]:
        """Search query and scrape top 5 results"""
        try:
            # Get search results
            search_urls = await self._get_search_results(query)
            
            if not search_urls:
                return {"error": "No search results found"}
            
            # Scrape top 5 URLs
            scraped_data = []
            for i, url in enumerate(search_urls[:5]):
                try:
                    content = await self._scrape_url(url)
                    if content:
                        scraped_data.append({
                            "rank": i + 1,
                            "url": url,
                            "title": content.get("title", ""),
                            "content": content.get("content", "")
                        })
                except Exception as e:
                    print(f"Failed to scrape {url}: {e}")
                    continue
            
            # Generate summary
            summary = self._generate_summary(scraped_data, query)
            
            return {
                "query": query,
                "timestamp": time.time(),
                "summary": summary,
                "sources": scraped_data
            }
            
        except Exception as e:
            return {"error": f"Search and scrape failed: {str(e)}"}
    
    async def _get_search_results(self, query: str) -> List[str]:
        """Get search result URLs from Google/DuckDuckGo"""
        urls = []
        
        try:
            # Try Google first
            urls = await self._search_google(query)
        except Exception as e:
            print(f"Google search failed: {e}")
            
        if not urls:
            try:
                # Fallback to DuckDuckGo
                urls = await self._search_duckduckgo(query)
            except Exception as e:
                print(f"DuckDuckGo search failed: {e}")
        
        return urls
    
    async def _search_google(self, query: str) -> List[str]:
        """Search Google and extract result URLs"""
        if not self.context:
            await self.initialize()
            
        page = await self.context.new_page()
        urls = []
        
        try:
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            await page.goto(search_url, wait_until="networkidle")
            
            # Extract result links
            links = await page.query_selector_all('a[href^="http"]:not([href*="google.com"])')
            
            for link in links[:10]:  # Get more than 5 in case some fail
                href = await link.get_attribute('href')
                if href and self._is_valid_url(href):
                    urls.append(href)
                    
        except Exception as e:
            print(f"Google search error: {e}")
        finally:
            await page.close()
            
        return urls
    
    async def _search_duckduckgo(self, query: str) -> List[str]:
        """Search DuckDuckGo and extract result URLs"""
        if not self.context:
            await self.initialize()
            
        page = await self.context.new_page()
        urls = []
        
        try:
            search_url = f"https://duckduckgo.com/?q={query.replace(' ', '+')}"
            await page.goto(search_url, wait_until="networkidle")
            
            # Wait for results to load
            await page.wait_for_selector('[data-result="result"]', timeout=5000)
            
            # Extract result links
            links = await page.query_selector_all('[data-result="result"] a[href^="http"]')
            
            for link in links[:10]:
                href = await link.get_attribute('href')
                if href and self._is_valid_url(href):
                    urls.append(href)
                    
        except Exception as e:
            print(f"DuckDuckGo search error: {e}")
        finally:
            await page.close()
            
        return urls
    
    async def _scrape_url(self, url: str) -> Dict[str, str]:
        """Scrape content from a single URL"""
        if not self.context:
            await self.initialize()
            
        page = await self.context.new_page()
        
        try:
            await page.goto(url, wait_until="networkidle", timeout=15000)
            
            # Get title
            title_element = await page.query_selector('title')
            title = await title_element.inner_text() if title_element else ""
            
            # Get main content
            content = await page.evaluate("""
                () => {
                    // Remove script and style elements
                    const scripts = document.querySelectorAll('script, style, nav, footer, header');
                    scripts.forEach(el => el.remove());
                    
                    // Get main content areas
                    const selectors = ['main', 'article', '.content', '#content', '.post', '.entry'];
                    for (const selector of selectors) {
                        const element = document.querySelector(selector);
                        if (element) {
                            return element.innerText;
                        }
                    }
                    
                    // Fallback to body
                    return document.body.innerText;
                }
            """)
            
            # Clean and truncate content
            cleaned_content = self._clean_text(content)[:2000]  # Limit to 2000 chars
            
            return {
                "title": title.strip(),
                "content": cleaned_content
            }
            
        except Exception as e:
            print(f"Scraping error for {url}: {e}")
            return {}
        finally:
            await page.close()
    
    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid for scraping"""
        invalid_domains = ['google.com', 'facebook.com', 'twitter.com', 'youtube.com']
        return not any(domain in url for domain in invalid_domains)
    
    def _clean_text(self, text: str) -> str:
        """Clean scraped text"""
        if not text:
            return ""
        
        # Remove extra whitespace and newlines
        cleaned = ' '.join(text.split())
        return cleaned.strip()
    
    def _generate_summary(self, scraped_data: List[Dict], query: str) -> str:
        """Generate a summary from scraped content"""
        if not scraped_data:
            return "No content found to summarize."
        
        # Simple extractive summary (you can replace with AI-based summarization)
        all_content = []
        
        for item in scraped_data:
            if item.get('content'):
                # Take first few sentences from each source
                sentences = item['content'].split('. ')[:3]
                all_content.extend(sentences)
        
        # Create summary
        summary_parts = []
        summary_parts.append(f"Based on the search for '{query}', here's what I found:")
        summary_parts.append("")
        
        # Add key points from each source
        for i, item in enumerate(scraped_data):
            if item.get('content') and item.get('title'):
                summary_parts.append(f"{i+1}. {item['title']}")
                # Add first sentence of content
                first_sentence = item['content'].split('.')[0] + '.'
                summary_parts.append(f"   {first_sentence}")
                summary_parts.append("")
        
        return '\n'.join(summary_parts)