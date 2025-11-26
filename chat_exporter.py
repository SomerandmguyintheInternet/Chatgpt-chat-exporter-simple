"""
ChatGPT Conversation Exporter
A modern Tkinter application for importing and exporting ChatGPT conversations.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
from bs4 import BeautifulSoup
import threading
from datetime import datetime
import re
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, WebDriverException


# ============================================================================
# THEME & DESIGN SYSTEM
# ============================================================================

class Theme:
    """Design system with Vita-style dark theme colors and spacing."""
    
    # Color palette
    BG_MAIN = "#020617"
    BG_ELEVATED = "#0f172a"
    BG_INPUT = "#111827"
    
    ACCENT = "#3b82f6"
    ACCENT_SOFT = "#1d4ed8"
    ACCENT_DARK = "#1e40af"
    
    TEXT_PRIMARY = "#e5e7eb"
    TEXT_SECONDARY = "#9ca3af"
    TEXT_PLACEHOLDER = "#6b7280"
    
    BORDER_SUBTLE = "#1f2937"
    BORDER_STRONG = "#374151"
    
    SUCCESS = "#22c55e"
    ERROR = "#ef4444"
    WARNING = "#f59e0b"
    
    # Spacing system
    XS = 4
    S = 8
    SM = 12
    M = 16
    L = 24
    XL = 32
    
    # Typography
    FONT_FAMILY = "Segoe UI"
    FONT_SIZE_NORMAL = 10
    FONT_SIZE_LARGE = 14
    FONT_SIZE_TITLE = 20


class VitaStyle:
    """Configure ttk styles for the dark theme."""
    
    @staticmethod
    def configure(root):
        style = ttk.Style(root)
        
        # Configure basic theme elements
        style.theme_use('clam')
        
        # Frame styling
        style.configure('TFrame', background=Theme.BG_MAIN)
        style.configure('Card.TFrame', background=Theme.BG_ELEVATED)
        
        # Label styling
        style.configure('TLabel',
                       background=Theme.BG_MAIN,
                       foreground=Theme.TEXT_PRIMARY,
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL))
        
        style.configure('Title.TLabel',
                       background=Theme.BG_ELEVATED,
                       foreground=Theme.TEXT_PRIMARY,
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_TITLE, 'bold'))
        
        style.configure('Subtitle.TLabel',
                       background=Theme.BG_ELEVATED,
                       foreground=Theme.TEXT_SECONDARY,
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL))
        
        style.configure('CardLabel.TLabel',
                       background=Theme.BG_ELEVATED,
                       foreground=Theme.TEXT_PRIMARY)
        
        style.configure('Secondary.TLabel',
                       background=Theme.BG_ELEVATED,
                       foreground=Theme.TEXT_SECONDARY,
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL - 1))
        
        # Button styling - Primary
        style.configure('Primary.TButton',
                       background=Theme.ACCENT,
                       foreground=Theme.TEXT_PRIMARY,
                       bordercolor=Theme.ACCENT,
                       focuscolor=Theme.ACCENT_SOFT,
                       padding=(Theme.M, Theme.S),
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL, 'bold'))
        
        style.map('Primary.TButton',
                 background=[('active', Theme.ACCENT_SOFT),
                           ('pressed', Theme.ACCENT_DARK)])
        
        # Button styling - Secondary
        style.configure('Secondary.TButton',
                       background=Theme.BG_ELEVATED,
                       foreground=Theme.TEXT_SECONDARY,
                       bordercolor=Theme.BORDER_STRONG,
                       padding=(Theme.M, Theme.S),
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL))
        
        style.map('Secondary.TButton',
                 background=[('active', Theme.BG_INPUT)],
                 foreground=[('active', Theme.TEXT_PRIMARY)])
        
        # Nav button styling
        style.configure('Nav.TButton',
                       background=Theme.BG_MAIN,
                       foreground=Theme.TEXT_SECONDARY,
                       bordercolor=Theme.BG_MAIN,
                       padding=(Theme.M, Theme.S),
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL))
        
        style.map('Nav.TButton',
                 background=[('active', Theme.BG_INPUT)],
                 foreground=[('active', Theme.TEXT_PRIMARY)])
        
        style.configure('NavActive.TButton',
                       background=Theme.BG_MAIN,
                       foreground=Theme.ACCENT,
                       bordercolor=Theme.ACCENT,
                       padding=(Theme.M, Theme.S),
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL, 'bold'))
        
        # Entry styling
        style.configure('TEntry',
                       fieldbackground=Theme.BG_INPUT,
                       background=Theme.BG_INPUT,
                       foreground=Theme.TEXT_PRIMARY,
                       bordercolor=Theme.BORDER_SUBTLE,
                       insertcolor=Theme.TEXT_PRIMARY,
                       padding=Theme.S)
        
        style.map('TEntry',
                 bordercolor=[('focus', Theme.ACCENT)])
        
        # Radiobutton styling
        style.configure('TRadiobutton',
                       background=Theme.BG_ELEVATED,
                       foreground=Theme.TEXT_PRIMARY,
                       indicatorcolor=Theme.ACCENT,
                       font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL))
        
        style.map('TRadiobutton',
                 background=[('active', Theme.BG_ELEVATED)],
                 indicatorcolor=[('selected', Theme.ACCENT)])
        
        # Progressbar styling
        style.configure('TProgressbar',
                       background=Theme.ACCENT,
                       troughcolor=Theme.BG_INPUT,
                       bordercolor=Theme.BORDER_SUBTLE,
                       darkcolor=Theme.ACCENT,
                       lightcolor=Theme.ACCENT)


# ============================================================================
# DATA MODELS
# ============================================================================

class Message:
    """Represents a single message in the conversation."""
    
    def __init__(self, role: str, content: str):
        self.role = role  # "user" or "assistant"
        self.content = content.strip()
    
    def __repr__(self):
        return f"Message(role={self.role}, content={self.content[:50]}...)"


class ConversationState:
    """Shared state for the conversation data."""
    
    def __init__(self):
        self.messages = []
        self.user_label = "YOU"
        self.ai_label = "AI"
        self.current_format = "at_label"  # at_label, simple_lines, custom_template
        self.custom_template = "${role_label}: ${content}"
    
    def clear(self):
        """Clear all messages."""
        self.messages = []
    
    def get_user_count(self):
        """Count user messages."""
        return sum(1 for msg in self.messages if msg.role == "user")
    
    def get_assistant_count(self):
        """Count assistant messages."""
        return sum(1 for msg in self.messages if msg.role == "assistant")


# ============================================================================
# HTML PARSER
# ============================================================================

class ChatGPTParser:
    """Parse ChatGPT shared conversation HTML with progressive loading."""
    
    @staticmethod
    def fetch_and_parse(url: str, progress_callback=None) -> list:
        """
        Fetch the shared chat URL using Selenium to load all messages progressively.
        Returns list of Message objects.
        Raises exceptions on failure.
        """
        driver = None
        try:
            # Setup Chrome options for headless browsing
            chrome_options = Options()
            chrome_options.add_argument('--headless=new')  # Run in background
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            if progress_callback:
                progress_callback("Launching browser...")
            
            # Initialize the Chrome driver
            driver = webdriver.Chrome(options=chrome_options)
            driver.set_page_load_timeout(30)
            
            if progress_callback:
                progress_callback("Loading page...")
            
            # Load the page
            driver.get(url)
            
            # Wait for the main content to load
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.TAG_NAME, "main"))
                )
            except TimeoutException:
                raise Exception("Page took too long to load. Please check the URL.")
            
            if progress_callback:
                progress_callback("Page loaded. Scrolling to load all messages...")
            
            # Progressive scrolling to load all messages
            last_height = driver.execute_script("return document.body.scrollHeight")
            scroll_attempts = 0
            max_scroll_attempts = 100  # Prevent infinite loops
            messages_loaded = 0
            stable_count = 0
            
            while scroll_attempts < max_scroll_attempts:
                # Scroll to top to load earlier messages
                driver.execute_script("window.scrollTo(0, 0);")
                time.sleep(1.0)  # Increased wait time
                
                # Scroll to bottom to load later messages
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1.0)  # Increased wait time
                
                # Count current messages using multiple selectors
                try:
                    # Try to find actual message containers
                    selectors = [
                        'div[data-message-author-role]',
                        'article',
                        'div.group',
                        'div[class*="ConversationTurn"]'
                    ]
                    
                    current_messages = 0
                    for selector in selectors:
                        elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        if elements:
                            current_messages = max(current_messages, len(elements))
                    
                    if current_messages > messages_loaded:
                        messages_loaded = current_messages
                        stable_count = 0
                        if progress_callback:
                            progress_callback(f"Loading messages... ({messages_loaded} found so far)")
                    else:
                        stable_count += 1
                except:
                    pass
                
                # Check if height changed
                new_height = driver.execute_script("return document.body.scrollHeight")
                
                # If both height and message count are stable, we're done
                if new_height == last_height:
                    scroll_attempts += 1
                else:
                    scroll_attempts = 0
                
                # Exit if message count has been stable for several attempts
                if stable_count >= 5:
                    break
                
                # Also exit if we found a reasonable number of messages and it's stable
                if messages_loaded >= 3 and stable_count >= 3:
                    break
                
                last_height = new_height
            
            if progress_callback:
                progress_callback(f"All messages loaded ({messages_loaded}+). Parsing content...")
            
            # Get the fully loaded HTML
            html_content = driver.page_source
            
            # Optional: Save HTML for debugging (uncomment if needed)
            # with open('debug_page.html', 'w', encoding='utf-8') as f:
            #     f.write(html_content)
            
            # Close the browser
            driver.quit()
            driver = None
            
            if progress_callback:
                progress_callback("Parsing messages...")
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(html_content, 'html.parser')
            
            messages = ChatGPTParser._parse_messages(soup)
            
            if not messages:
                raise Exception("No messages found. The page structure might have changed or the link is invalid.")
            
            return messages
            
        except WebDriverException as e:
            error_msg = str(e)
            if "chromedriver" in error_msg.lower() or "chrome" in error_msg.lower():
                raise Exception(
                    "Chrome browser or ChromeDriver not found.\n\n"
                    "Please install Google Chrome and ensure it's up to date.\n"
                    "The app will automatically download the matching ChromeDriver."
                )
            raise Exception(f"Browser error: {error_msg}")
            
        except Exception as e:
            raise e
            
        finally:
            if driver:
                try:
                    driver.quit()
                except:
                    pass
    
    @staticmethod
    def _parse_messages(soup) -> list:
        """Parse messages from the fully loaded HTML."""
        messages = []
        
        # Strategy 1: Look for data-message-author-role attribute (most reliable)
        message_containers = soup.find_all('div', attrs={'data-message-author-role': True})
        
        if message_containers:
            for container in message_containers:
                role_attr = container.get('data-message-author-role', '').lower()
                role = "user" if 'user' in role_attr else "assistant"
                content = ChatGPTParser._extract_content(container)
                
                # Filter out UI elements (too short or contains spam keywords)
                if content and len(content) > 15 and not ChatGPTParser._is_ui_element(content):
                    messages.append(Message(role, content))
            
            if messages:
                return messages
        
        # Strategy 2: Look for main conversation container first, then find messages
        main_container = soup.find('main') or soup.find('div', class_=re.compile(r'conversation|chat', re.I))
        
        if main_container:
            # Look for article tags within main (common in ChatGPT shared links)
            articles = main_container.find_all('article')
            if articles:
                for article in articles:
                    role = ChatGPTParser._extract_role(article)
                    content = ChatGPTParser._extract_content(article)
                    if content and len(content) > 15 and not ChatGPTParser._is_ui_element(content):
                        messages.append(Message(role, content))
                
                if messages:
                    return messages
            
            # Look for divs with specific message patterns
            message_divs = main_container.find_all('div', class_=re.compile(r'group|message', re.I))
            if message_divs:
                for div in message_divs:
                    # Skip if it's likely a container
                    if len(div.find_all('div', recursive=False)) > 3:
                        continue
                    
                    role = ChatGPTParser._extract_role(div)
                    content = ChatGPTParser._extract_content(div)
                    if content and len(content) > 15 and not ChatGPTParser._is_ui_element(content):
                        messages.append(Message(role, content))
                
                if messages:
                    return messages
        
        # Strategy 3: Look for conversation-turn or message classes globally
        patterns = [
            re.compile(r'conversation-turn', re.I),
            re.compile(r'text-message', re.I)
        ]
        
        for pattern in patterns:
            containers = soup.find_all('div', class_=pattern)
            if containers:
                for container in containers:
                    role = ChatGPTParser._extract_role(container)
                    content = ChatGPTParser._extract_content(container)
                    if content and len(content) > 15 and not ChatGPTParser._is_ui_element(content):
                        messages.append(Message(role, content))
                if messages:
                    return messages
        
        if not messages:
            raise Exception("No valid messages found. This might not be a ChatGPT conversation link.")
        
        return messages
    
    @staticmethod
    def _is_ui_element(text: str) -> bool:
        """Check if text looks like a UI element rather than a message."""
        text_lower = text.lower()
        
        # Common UI spam keywords
        spam_keywords = [
            'cookie preferences',
            'log in to see if you qualify',
            'maybe later',
            'try go, free',
            'can make mistakes',
            'see cookie',
            'faster responses',
            'file upload limits',
            'free for the next',
            'sign up',
            'terms of service',
            'privacy policy'
        ]
        
        # Check for spam keywords
        for keyword in spam_keywords:
            if keyword in text_lower:
                return True
        
        # Check if it's mostly UI text (very short sentences, lots of buttons)
        if text.count('Log in') > 1 or text.count('Maybe later') > 0:
            return True
        
        # Check if text is too repetitive (same phrase multiple times)
        words = text.split()
        if len(words) < 10 and len(set(words)) < len(words) * 0.5:
            return True
        
        return False
    
    @staticmethod
    def _extract_role(container) -> str:
        """Determine if message is from user or assistant."""
        # Check for explicit role attributes
        role_attr = container.get('data-message-author-role', '').lower()
        if role_attr:
            if 'user' in role_attr:
                return "user"
            elif 'assistant' in role_attr:
                return "assistant"
        
        # Check for role indicators in classes
        classes = ' '.join(container.get('class', [])).lower()
        if 'user' in classes:
            return "user"
        elif 'assistant' in classes or 'gpt' in classes or 'bot' in classes:
            return "assistant"
        
        # Check for text indicators in the first 200 characters
        text = container.get_text()[:200].lower()
        
        # Look for common labels
        if text.startswith('you') or '\nyou\n' in text or 'user' in text[:50]:
            return "user"
        elif 'chatgpt' in text[:50] or 'assistant' in text[:50] or text.startswith('ai'):
            return "assistant"
        
        # Check for avatar or author indicators
        author_indicators = container.find_all(['span', 'div'], class_=re.compile(r'author|name|avatar', re.I))
        for indicator in author_indicators:
            indicator_text = indicator.get_text().lower()
            if 'you' in indicator_text or 'user' in indicator_text:
                return "user"
            elif 'chatgpt' in indicator_text or 'assistant' in indicator_text:
                return "assistant"
        
        # Default to alternating (will be handled by caller)
        return "user"
    
    @staticmethod
    def _extract_content(container) -> str:
        """Extract the message content from container."""
        # Remove script, style, and other non-content elements
        for element in container.find_all(['script', 'style', 'button', 'svg', 'header', 'footer', 'nav']):
            element.decompose()
        
        # Remove elements with UI-related classes
        ui_patterns = [
            re.compile(r'menu|nav|button|footer|header|cookie|banner|popup|modal', re.I)
        ]
        for pattern in ui_patterns:
            for element in container.find_all(class_=pattern):
                element.decompose()
        
        # Look for the main content area - try multiple strategies
        content_candidates = []
        
        # Strategy 1: Look for markdown/prose content (ChatGPT uses this)
        markdown_content = container.find('div', class_=re.compile(r'markdown|prose', re.I))
        if markdown_content:
            content_candidates.append(markdown_content)
        
        # Strategy 2: Look for text content divs
        text_content = container.find('div', class_=re.compile(r'text|content|body|message-content', re.I))
        if text_content:
            content_candidates.append(text_content)
        
        # Strategy 3: Direct children
        direct_children = [child for child in container.find_all('div', recursive=False) 
                          if not child.find_all('div', recursive=False)]
        if direct_children:
            content_candidates.extend(direct_children[:3])  # Limit to first 3
        
        # Strategy 4: The container itself
        content_candidates.append(container)
        
        # Extract text from candidates
        for candidate in content_candidates:
            if not candidate:
                continue
            
            # Get text, preserving paragraph structure
            paragraphs = candidate.find_all(['p', 'li', 'pre', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
            if paragraphs:
                text_parts = []
                for p in paragraphs:
                    # Skip if this paragraph has nested message structures
                    if p.find('article') or p.find(attrs={'data-message-author-role': True}):
                        continue
                    
                    p_text = p.get_text(separator=' ', strip=True)
                    if p_text and len(p_text) > 5:
                        # Remove UI spam
                        if not ChatGPTParser._is_ui_element(p_text):
                            text_parts.append(p_text)
                
                if text_parts:
                    full_text = '\n\n'.join(text_parts)
                    # Final cleanup
                    full_text = re.sub(r'\n{3,}', '\n\n', full_text)
                    full_text = re.sub(r' {2,}', ' ', full_text)
                    return full_text.strip()
            
            # Fallback: get all text from candidate
            text = candidate.get_text(separator='\n', strip=True)
            if text and len(text) > 10:
                # Clean up excessive whitespace
                text = re.sub(r'\n{3,}', '\n\n', text)
                text = re.sub(r' {2,}', ' ', text)
                text = text.strip()
                
                # Make sure it's not just UI text
                if not ChatGPTParser._is_ui_element(text):
                    return text
        
        return ""
    
    @staticmethod
    def _fallback_parse(soup) -> list:
        """Fallback parsing strategy when structure is unclear."""
        messages = []
        
        # Look for any substantial text blocks
        all_divs = soup.find_all('div', recursive=True)
        
        potential_messages = []
        for div in all_divs:
            # Skip if it has too many child divs (likely a container)
            if len(div.find_all('div')) > 5:
                continue
            
            text = div.get_text(strip=True)
            if 50 < len(text) < 5000:  # Reasonable message length
                potential_messages.append((div, text))
        
        # Remove duplicates (nested content)
        unique_messages = []
        seen_texts = set()
        for div, text in potential_messages:
            if text not in seen_texts:
                seen_texts.add(text)
                unique_messages.append((div, text))
        
        # Alternate roles
        role = "user"
        for div, text in unique_messages[:200]:  # Limit to prevent memory issues
            messages.append(Message(role, text))
            role = "assistant" if role == "user" else "user"
        
        return messages


# ============================================================================
# EXPORT FORMATTERS
# ============================================================================

class ExportFormatter:
    """Format conversation messages for export."""
    
    @staticmethod
    def format_at_label(messages, user_label, ai_label) -> str:
        """Format as @Label:{content}; style."""
        output = []
        for msg in messages:
            label = user_label if msg.role == "user" else ai_label
            # Escape content if needed
            content = msg.content.replace('{', '{{').replace('}', '}}')
            output.append(f"@{label}:{{{content}}};")
        return '\n'.join(output)
    
    @staticmethod
    def format_simple_lines(messages, user_label, ai_label) -> str:
        """Format as Label: content with line breaks."""
        output = []
        for msg in messages:
            label = user_label if msg.role == "user" else ai_label
            output.append(f"{label}: {msg.content}")
        return '\n'.join(output)
    
    @staticmethod
    def format_custom_template(messages, user_label, ai_label, template) -> str:
        """Format using custom template with placeholders."""
        output = []
        for msg in messages:
            role_label = user_label if msg.role == "user" else ai_label
            
            # Replace placeholders
            formatted = template
            formatted = formatted.replace('${user_label}', user_label)
            formatted = formatted.replace('${ai_label}', ai_label)
            formatted = formatted.replace('${role}', msg.role)
            formatted = formatted.replace('${role_label}', role_label)
            formatted = formatted.replace('${content}', msg.content)
            
            output.append(formatted)
        
        return '\n'.join(output)
    
    @staticmethod
    def format_conversation(state: ConversationState) -> str:
        """Format conversation based on current state settings."""
        if not state.messages:
            return ""
        
        if state.current_format == "at_label":
            return ExportFormatter.format_at_label(
                state.messages, state.user_label, state.ai_label)
        elif state.current_format == "simple_lines":
            return ExportFormatter.format_simple_lines(
                state.messages, state.user_label, state.ai_label)
        elif state.current_format == "custom_template":
            return ExportFormatter.format_custom_template(
                state.messages, state.user_label, state.ai_label,
                state.custom_template)
        
        return ""


# ============================================================================
# UTILITY WIDGETS
# ============================================================================

class Card(ttk.Frame):
    """A card-style container with elevated background."""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, style='Card.TFrame', **kwargs)
        self.configure(padding=Theme.L)


class Divider(tk.Frame):
    """A horizontal divider line."""
    
    def __init__(self, parent):
        super().__init__(parent, height=1, bg=Theme.BORDER_STRONG)
        self.pack_propagate(False)


class PlaceholderEntry(ttk.Entry):
    """Entry widget with placeholder text."""
    
    def __init__(self, parent, placeholder="", **kwargs):
        super().__init__(parent, **kwargs)
        self.placeholder = placeholder
        self.placeholder_active = True
        
        self.bind('<FocusIn>', self._on_focus_in)
        self.bind('<FocusOut>', self._on_focus_out)
        
        self._show_placeholder()
    
    def _show_placeholder(self):
        if not self.get():
            self.insert(0, self.placeholder)
            self.configure(foreground=Theme.TEXT_PLACEHOLDER)
            self.placeholder_active = True
    
    def _hide_placeholder(self):
        if self.placeholder_active:
            self.delete(0, tk.END)
            self.configure(foreground=Theme.TEXT_PRIMARY)
            self.placeholder_active = False
    
    def _on_focus_in(self, event):
        self._hide_placeholder()
    
    def _on_focus_out(self, event):
        if not self.get():
            self._show_placeholder()
    
    def get_value(self):
        """Get actual value (not placeholder)."""
        if self.placeholder_active:
            return ""
        return self.get()


# ============================================================================
# PAGES
# ============================================================================

class WelcomePage(ttk.Frame):
    """Welcome page - first impression and navigation."""
    
    def __init__(self, parent, app):
        super().__init__(parent, style='TFrame')
        self.app = app
        self._build_ui()
    
    def _build_ui(self):
        # Center container
        container = ttk.Frame(self, style='TFrame')
        container.place(relx=0.5, rely=0.5, anchor='center')
        
        # Main card
        card = Card(container, width=600)
        card.pack()
        
        # App title
        title = ttk.Label(card, text="ChatGPT Conversation Exporter",
                         style='Title.TLabel')
        title.pack(pady=(0, Theme.SM))
        
        # Subtitle
        subtitle_text = ("Paste a shared ChatGPT link, analyze the conversation,\n"
                        "and export it in custom formats.")
        subtitle = ttk.Label(card, text=subtitle_text,
                           style='Subtitle.TLabel', justify='center')
        subtitle.pack(pady=(0, Theme.L))
        
        # Divider
        divider = Divider(card)
        divider.pack(fill='x', pady=Theme.M)
        
        # Quick nav buttons
        btn_frame = ttk.Frame(card, style='Card.TFrame')
        btn_frame.pack(pady=Theme.L)
        
        start_btn = ttk.Button(btn_frame, text="Start – Import Chat",
                              style='Primary.TButton',
                              command=lambda: self.app.show_page('import'))
        start_btn.pack(side='left', padx=Theme.S)
        
        export_btn = ttk.Button(btn_frame, text="Go to Export Options",
                               style='Secondary.TButton',
                               command=lambda: self.app.show_page('export'))
        export_btn.pack(side='left', padx=Theme.S)
        
        # Info bullets
        info_frame = ttk.Frame(card, style='Card.TFrame')
        info_frame.pack(pady=Theme.L)
        
        bullets = [
            "✔ Distinguish between your messages and AI's replies",
            "✔ Export in multiple text formats",
            "✔ Customize labels like YOU/AI to any names"
        ]
        
        for bullet in bullets:
            label = ttk.Label(info_frame, text=bullet, style='Secondary.TLabel')
            label.pack(anchor='w', pady=Theme.XS)
        
        # Footer version
        version = ttk.Label(card, text="v0.1 – Local only, no data stored.",
                          style='Secondary.TLabel')
        version.pack(side='bottom', anchor='e', pady=(Theme.L, 0))


class ImportPage(ttk.Frame):
    """Import page - fetch and parse ChatGPT conversations."""
    
    def __init__(self, parent, app):
        super().__init__(parent, style='TFrame')
        self.app = app
        self._build_ui()
    
    def _build_ui(self):
        # Scrollable container
        canvas = tk.Canvas(self, bg=Theme.BG_MAIN, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient='vertical', command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas, style='TFrame')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Main card
        card = Card(scrollable_frame)
        card.pack(padx=Theme.XL, pady=Theme.XL, fill='both', expand=True)
        
        # Header
        title = ttk.Label(card, text="Step 1 – Paste your ChatGPT shared link",
                         style='Title.TLabel',
                         font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LARGE, 'bold'))
        title.pack(anchor='w', pady=(0, Theme.S))
        
        subtitle = ttk.Label(card,
                           text="The app will download the conversation, detect who said what, and prepare it for export.",
                           style='CardLabel.TLabel', wraplength=700)
        subtitle.pack(anchor='w', pady=(0, Theme.L))
        
        # URL input section
        url_label = ttk.Label(card, text="Chat URL", style='CardLabel.TLabel',
                            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL, 'bold'))
        url_label.pack(anchor='w', pady=(0, Theme.S))
        
        self.url_entry = PlaceholderEntry(card, placeholder="https://chatgpt.com/share/...")
        self.url_entry.pack(fill='x', pady=(0, Theme.S))
        self.url_entry.bind('<Return>', lambda e: self._fetch_conversation())
        
        url_hint = ttk.Label(card, text="Make sure the link is publicly shareable.",
                           style='Secondary.TLabel')
        url_hint.pack(anchor='w', pady=(0, Theme.L))
        
        # Action buttons
        action_frame = ttk.Frame(card, style='Card.TFrame')
        action_frame.pack(fill='x', pady=(0, Theme.L))
        
        ttk.Button(action_frame, text="Back to Welcome",
                  style='Secondary.TButton',
                  command=lambda: self.app.show_page('welcome')).pack(side='left')
        
        ttk.Button(action_frame, text="Fetch & Parse",
                  style='Primary.TButton',
                  command=self._fetch_conversation).pack(side='right')
        
        # Progress bar
        self.progress = ttk.Progressbar(card, mode='indeterminate')
        # Don't pack initially
        
        # Status section
        self.status_label = ttk.Label(card, text="Ready.",
                                     style='CardLabel.TLabel')
        self.status_label.pack(anchor='w', pady=(0, Theme.M))
        
        # Summary section (hidden initially)
        self.summary_frame = ttk.Frame(card, style='Card.TFrame')
        
        summary_title = ttk.Label(self.summary_frame, text="Parsed Results",
                                 style='CardLabel.TLabel',
                                 font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL, 'bold'))
        summary_title.pack(anchor='w', pady=(0, Theme.S))
        
        self.summary_text = ttk.Label(self.summary_frame, text="",
                                     style='CardLabel.TLabel')
        self.summary_text.pack(anchor='w', pady=(0, Theme.M))
        
        ttk.Button(self.summary_frame, text="Continue to Export →",
                  style='Primary.TButton',
                  command=lambda: self.app.show_page('export')).pack(anchor='e')
    
    def _fetch_conversation(self):
        """Fetch and parse the conversation from URL."""
        url = self.url_entry.get_value()
        
        if not url:
            messagebox.showerror("Error", "Please paste a URL.", parent=self.winfo_toplevel())
            return
        
        if not url.startswith('http'):
            result = messagebox.askyesno("Warning",
                                        "URL doesn't start with http/https. Continue anyway?",
                                        parent=self.winfo_toplevel())
            if not result:
                return
        
        # Update UI
        self.status_label.configure(text="Fetching conversation...",
                                   foreground=Theme.TEXT_SECONDARY)
        self.progress.pack(fill='x', pady=(0, Theme.M))
        self.progress.start()
        self.summary_frame.pack_forget()
        
        # Run in thread to avoid freezing UI
        thread = threading.Thread(target=self._fetch_thread, args=(url,))
        thread.daemon = True
        thread.start()
    
    def _fetch_thread(self, url):
        """Background thread for fetching and parsing."""
        try:
            # Progress callback to update UI
            def update_progress(message):
                self.after(0, lambda: self.status_label.configure(
                    text=message,
                    foreground=Theme.TEXT_SECONDARY
                ))
            
            messages = ChatGPTParser.fetch_and_parse(url, progress_callback=update_progress)
            
            # Update state
            self.app.state.messages = messages
            
            # Update UI on main thread
            self.after(0, self._on_fetch_success)
            
        except requests.RequestException as e:
            self.after(0, lambda: self._on_fetch_error(
                f"Could not fetch the page. Check your internet connection or make sure the link is still valid.\n\nError: {str(e)}"
            ))
        except Exception as e:
            self.after(0, lambda: self._on_fetch_error(
                f"Error parsing the conversation.\n\nError: {str(e)}"
            ))
    
    def _on_fetch_success(self):
        """Handle successful fetch."""
        self.progress.stop()
        self.progress.pack_forget()
        
        user_count = self.app.state.get_user_count()
        assistant_count = self.app.state.get_assistant_count()
        total = len(self.app.state.messages)
        
        self.status_label.configure(
            text=f"Parsed {total} messages (User: {user_count}, AI: {assistant_count}). "
                 "You can now configure export options.",
            foreground=Theme.SUCCESS
        )
        
        # Show summary
        summary = f"Total messages: {total}\nUser messages: {user_count}\nAI messages: {assistant_count}"
        self.summary_text.configure(text=summary)
        self.summary_frame.pack(fill='x', pady=(0, Theme.M))
    
    def _on_fetch_error(self, error_msg):
        """Handle fetch error."""
        self.progress.stop()
        self.progress.pack_forget()
        
        self.status_label.configure(
            text=f"Error: {error_msg.split(chr(10))[0]}",
            foreground=Theme.ERROR
        )
        
        messagebox.showerror("Error fetching chat", error_msg, parent=self.winfo_toplevel())


class ExportPage(ttk.Frame):
    """Export page - customize labels, format, and save."""
    
    def __init__(self, parent, app):
        super().__init__(parent, style='TFrame')
        self.app = app
        self._build_ui()
    
    def _build_ui(self):
        # Scrollable container
        canvas = tk.Canvas(self, bg=Theme.BG_MAIN, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient='vertical', command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas, style='TFrame')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Main card
        card = Card(scrollable_frame)
        card.pack(padx=Theme.XL, pady=Theme.XL, fill='both', expand=True)
        
        # Header
        title = ttk.Label(card, text="Step 2 – Customize and Export",
                         style='Title.TLabel',
                         font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LARGE, 'bold'))
        title.pack(anchor='w', pady=(0, Theme.S))
        
        subtitle = ttk.Label(card,
                           text="Choose labels and format, preview the result, then save to a file.",
                           style='CardLabel.TLabel', wraplength=700)
        subtitle.pack(anchor='w', pady=(0, Theme.L))
        
        # Label customization
        labels_frame = ttk.Frame(card, style='Card.TFrame')
        labels_frame.pack(fill='x', pady=(0, Theme.L))
        
        # Left column - User label
        left_col = ttk.Frame(labels_frame, style='Card.TFrame')
        left_col.pack(side='left', fill='x', expand=True, padx=(0, Theme.M))
        
        user_label_lbl = ttk.Label(left_col, text="Label for your messages",
                                   style='CardLabel.TLabel',
                                   font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL, 'bold'))
        user_label_lbl.pack(anchor='w', pady=(0, Theme.S))
        
        self.user_label_entry = ttk.Entry(left_col)
        self.user_label_entry.insert(0, self.app.state.user_label)
        self.user_label_entry.pack(fill='x', pady=(0, Theme.S))
        self.user_label_entry.bind('<KeyRelease>', self._on_label_change)
        
        user_hint = ttk.Label(left_col,
                            text="You can set this to your name, e.g. 'Sambodhi'.",
                            style='Secondary.TLabel', wraplength=300)
        user_hint.pack(anchor='w')
        
        # Right column - AI label
        right_col = ttk.Frame(labels_frame, style='Card.TFrame')
        right_col.pack(side='left', fill='x', expand=True, padx=(Theme.M, 0))
        
        ai_label_lbl = ttk.Label(right_col, text="Label for AI messages",
                                style='CardLabel.TLabel',
                                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL, 'bold'))
        ai_label_lbl.pack(anchor='w', pady=(0, Theme.S))
        
        self.ai_label_entry = ttk.Entry(right_col)
        self.ai_label_entry.insert(0, self.app.state.ai_label)
        self.ai_label_entry.pack(fill='x', pady=(0, Theme.S))
        self.ai_label_entry.bind('<KeyRelease>', self._on_label_change)
        
        ai_hint = ttk.Label(right_col,
                          text="Set this to anything, e.g. 'ChatGPT', 'Assistant', or 'Bot'.",
                          style='Secondary.TLabel', wraplength=300)
        ai_hint.pack(anchor='w')
        
        # Format selection
        format_frame = ttk.LabelFrame(card, text="Output format",
                                     style='Card.TFrame', padding=Theme.M)
        format_frame.pack(fill='x', pady=(0, Theme.L))
        
        self.format_var = tk.StringVar(value=self.app.state.current_format)
        
        # Option 1: @Label format
        opt1 = ttk.Radiobutton(format_frame, text="@Label format",
                              variable=self.format_var, value="at_label",
                              command=self._on_format_change)
        opt1.pack(anchor='w', pady=(0, Theme.XS))
        
        example1 = ttk.Label(format_frame,
                           text="Example: @YOU:{Hello, how are you?};@AI:{I'm great, thanks!};",
                           style='Secondary.TLabel',
                           font=('Courier New', Theme.FONT_SIZE_NORMAL - 1))
        example1.pack(anchor='w', padx=(Theme.L, 0), pady=(0, Theme.M))
        
        # Option 2: Simple lines
        opt2 = ttk.Radiobutton(format_frame, text="Simple lines",
                              variable=self.format_var, value="simple_lines",
                              command=self._on_format_change)
        opt2.pack(anchor='w', pady=(0, Theme.XS))
        
        example2_text = "Example:\nYOU: Hello, how are you?\nAI: I'm great, thanks!"
        example2 = ttk.Label(format_frame, text=example2_text,
                           style='Secondary.TLabel',
                           font=('Courier New', Theme.FONT_SIZE_NORMAL - 1))
        example2.pack(anchor='w', padx=(Theme.L, 0), pady=(0, Theme.M))
        
        # Option 3: Custom template
        opt3 = ttk.Radiobutton(format_frame, text="Custom template (advanced)",
                              variable=self.format_var, value="custom_template",
                              command=self._on_format_change)
        opt3.pack(anchor='w', pady=(0, Theme.S))
        
        self.template_text = tk.Text(format_frame, height=3, width=60,
                                    bg=Theme.BG_INPUT, fg=Theme.TEXT_PRIMARY,
                                    insertbackground=Theme.TEXT_PRIMARY,
                                    font=('Courier New', Theme.FONT_SIZE_NORMAL),
                                    borderwidth=1, relief='solid')
        self.template_text.insert('1.0', self.app.state.custom_template)
        self.template_text.pack(fill='x', padx=(Theme.L, 0), pady=(0, Theme.S))
        self.template_text.bind('<KeyRelease>', self._on_template_change)
        
        template_doc = ttk.Label(format_frame,
                               text="Available: ${user_label}, ${ai_label}, ${role}, ${role_label}, ${content}",
                               style='Secondary.TLabel')
        template_doc.pack(anchor='w', padx=(Theme.L, 0))
        
        # Preview area
        preview_lbl = ttk.Label(card, text="Preview",
                              style='CardLabel.TLabel',
                              font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL, 'bold'))
        preview_lbl.pack(anchor='w', pady=(Theme.L, Theme.S))
        
        preview_frame = ttk.Frame(card, style='Card.TFrame')
        preview_frame.pack(fill='both', expand=True, pady=(0, Theme.L))
        
        preview_scroll = ttk.Scrollbar(preview_frame)
        preview_scroll.pack(side='right', fill='y')
        
        self.preview_text = tk.Text(preview_frame, height=15, width=80,
                                   bg=Theme.BG_INPUT, fg=Theme.TEXT_PRIMARY,
                                   font=('Courier New', Theme.FONT_SIZE_NORMAL),
                                   yscrollcommand=preview_scroll.set,
                                   borderwidth=1, relief='solid',
                                   state='disabled')
        self.preview_text.pack(side='left', fill='both', expand=True)
        preview_scroll.config(command=self.preview_text.yview)
        
        # Action buttons
        action_frame = ttk.Frame(card, style='Card.TFrame')
        action_frame.pack(fill='x')
        
        ttk.Button(action_frame, text="Refresh preview",
                  style='Secondary.TButton',
                  command=self._update_preview).pack(side='left')
        
        ttk.Button(action_frame, text="Save to file...",
                  style='Primary.TButton',
                  command=self._save_to_file).pack(side='right')
        
        # Initial preview
        self._update_preview()
    
    def _on_label_change(self, event=None):
        """Update state and preview when labels change."""
        self.app.state.user_label = self.user_label_entry.get() or "YOU"
        self.app.state.ai_label = self.ai_label_entry.get() or "AI"
        self._update_preview()
    
    def _on_format_change(self):
        """Update state and preview when format changes."""
        self.app.state.current_format = self.format_var.get()
        self._update_preview()
    
    def _on_template_change(self, event=None):
        """Update state and preview when template changes."""
        self.app.state.custom_template = self.template_text.get('1.0', 'end-1c')
        if self.app.state.current_format == "custom_template":
            self._update_preview()
    
    def _update_preview(self):
        """Regenerate preview based on current settings."""
        if not self.app.state.messages:
            self.preview_text.configure(state='normal')
            self.preview_text.delete('1.0', tk.END)
            self.preview_text.insert('1.0',
                                    "No conversation loaded yet. Import a chat first.")
            self.preview_text.configure(state='disabled', fg=Theme.TEXT_PLACEHOLDER)
            return
        
        # Generate preview (limit to first 30 messages for performance)
        preview_messages = self.app.state.messages[:30]
        original_messages = self.app.state.messages
        self.app.state.messages = preview_messages
        
        try:
            content = ExportFormatter.format_conversation(self.app.state)
            
            # Add truncation note if needed
            if len(original_messages) > 30:
                content += f"\n\n...preview truncated; full export will contain all {len(original_messages)} messages."
            
            self.preview_text.configure(state='normal', fg=Theme.TEXT_PRIMARY)
            self.preview_text.delete('1.0', tk.END)
            self.preview_text.insert('1.0', content)
            self.preview_text.configure(state='disabled')
            
        finally:
            self.app.state.messages = original_messages
    
    def _save_to_file(self):
        """Save the formatted conversation to a file."""
        if not self.app.state.messages:
            messagebox.showwarning("No data",
                                  "No conversation loaded yet. Import a chat first.",
                                  parent=self.winfo_toplevel())
            return
        
        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_filename = f"chat_export_{timestamp}.txt"
        
        # Get the root window
        root = self.winfo_toplevel()
        
        # Ensure window is focused
        root.lift()
        root.focus_force()
        root.update()
        
        # Open save dialog with parent window
        filepath = filedialog.asksaveasfilename(
            parent=root,
            title="Save Chat Export",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=default_filename,
            initialdir=""
        )
        
        if not filepath:
            # User cancelled
            return
        
        # Generate full content
        content = ExportFormatter.format_conversation(self.app.state)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            messagebox.showinfo("Success",
                              f"Saved successfully as:\n{filepath}",
                              parent=root)
        except Exception as e:
            messagebox.showerror("Error saving file",
                               f"Could not save file.\n\nError: {str(e)}",
                               parent=root)


# ============================================================================
# NAVIGATION BAR
# ============================================================================

class NavigationBar(ttk.Frame):
    """Top navigation bar with app name and page buttons."""
    
    def __init__(self, parent, app):
        super().__init__(parent, style='TFrame', height=50)
        self.app = app
        self.nav_buttons = {}
        self._build_ui()
    
    def _build_ui(self):
        self.pack_propagate(False)
        
        # App name on left
        app_name = ttk.Label(self, text="ChatGPT Exporter",
                           style='TLabel',
                           font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_NORMAL, 'bold'))
        app_name.pack(side='left', padx=Theme.L)
        
        # Nav buttons on right
        btn_frame = ttk.Frame(self, style='TFrame')
        btn_frame.pack(side='right', padx=Theme.L)
        
        pages = [
            ('welcome', 'Welcome'),
            ('import', 'Import'),
            ('export', 'Export')
        ]
        
        for page_id, page_label in pages:
            btn = ttk.Button(btn_frame, text=page_label,
                           style='Nav.TButton',
                           command=lambda p=page_id: self.app.show_page(p))
            btn.pack(side='left', padx=Theme.XS)
            self.nav_buttons[page_id] = btn
        
        # Set initial active state
        self.set_active_page('welcome')
    
    def set_active_page(self, page_id):
        """Update nav button styling to show active page."""
        for pid, btn in self.nav_buttons.items():
            if pid == page_id:
                btn.configure(style='NavActive.TButton')
            else:
                btn.configure(style='Nav.TButton')


# ============================================================================
# MAIN APPLICATION
# ============================================================================

class ChatExporterApp:
    """Main application controller."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ChatGPT Conversation Exporter")
        
        # Set minimum size and center window
        self.root.minsize(1000, 650)
        self._center_window(1000, 650)
        
        # Configure theme
        self.root.configure(bg=Theme.BG_MAIN)
        VitaStyle.configure(self.root)
        
        # Shared state
        self.state = ConversationState()
        
        # Build UI
        self._build_ui()
        
        # Show welcome page initially
        self.show_page('welcome')
    
    def _center_window(self, width, height):
        """Center the window on screen."""
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def _build_ui(self):
        """Build the main UI structure."""
        # Main container
        main_container = ttk.Frame(self.root, style='TFrame', padding=Theme.L)
        main_container.pack(fill='both', expand=True)
        
        # Navigation bar
        self.nav_bar = NavigationBar(main_container, self)
        self.nav_bar.pack(fill='x', pady=(0, Theme.L))
        
        # Content area (page container)
        self.content_area = ttk.Frame(main_container, style='TFrame')
        self.content_area.pack(fill='both', expand=True)
        
        # Create all pages
        self.pages = {
            'welcome': WelcomePage(self.content_area, self),
            'import': ImportPage(self.content_area, self),
            'export': ExportPage(self.content_area, self)
        }
        
        # Stack all pages in the same location
        for page in self.pages.values():
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
    
    def show_page(self, page_id):
        """Show the specified page."""
        if page_id in self.pages:
            self.pages[page_id].lift()
            self.nav_bar.set_active_page(page_id)
    
    def run(self):
        """Start the application."""
        self.root.mainloop()


# ============================================================================
# ENTRY POINT
# ============================================================================

def main():
    """Application entry point."""
    app = ChatExporterApp()
    app.run()


if __name__ == '__main__':
    main()
