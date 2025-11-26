# ChatGPT Conversation Exporter

A modern desktop application for importing ChatGPT shared conversations and exporting them in customizable text formats.

![Version](https://img.shields.io/badge/version-0.1-blue)
![Python](https://img.shields.io/badge/python-3.7+-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## Features

✔ **Import ChatGPT Conversations**: Paste a publicly shared ChatGPT link to download and parse the conversation  
✔ **Progressive Loading**: Automatically scrolls through the entire conversation to capture ALL messages (even 200+ message threads)  
✔ **Smart Message Detection**: Automatically distinguishes between user and AI messages  
✔ **Customizable Labels**: Replace "YOU" and "AI" with any custom names  
✔ **Multiple Export Formats**:
  - `@Label` format: `@YOU:{message};@AI:{response};`
  - Simple lines: `YOU: message` on separate lines
  - Custom templates: Define your own format with placeholders
✔ **Live Preview**: See formatted output before saving  
✔ **Modern Dark UI**: Beautiful Vita-style dark theme with excellent contrast  
✔ **Local & Private**: All processing happens locally—no data is stored or sent anywhere

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)
- **Google Chrome browser** (required for progressive message loading)

### Setup

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install requests beautifulsoup4 selenium
```

**Note**: The app uses Selenium with Chrome to progressively load all messages from ChatGPT shared links. Chrome will run in headless mode (invisible background process) during import.

## Usage

### Running the Application

```bash
python chat_exporter.py
```

### Workflow

1. **Welcome Page**
   - Introduction and quick navigation
   - Click "Start – Import Chat" to begin

2. **Import Page**
   - Paste your ChatGPT shared link (e.g., `https://chatgpt.com/share/...`)
   - Click "Fetch & Parse" to download and analyze the conversation
   - The app will automatically scroll through the entire conversation to load ALL messages
   - Real-time progress updates show how many messages have been found
   - View parsing results (total messages, user vs AI counts)
   - Continue to Export

3. **Export Page**
   - Customize labels for user and AI messages
   - Choose your preferred export format:
     - **@Label format**: Compact format with `@` prefix
     - **Simple lines**: Human-readable format with labels and colons
     - **Custom template**: Advanced users can define custom formats
   - Preview the formatted output
   - Save to file with timestamp

### Export Format Examples

#### @Label Format
```
@YOU:{Hello, how are you?};
@AI:{I'm doing great, thanks for asking!};
@YOU:{Can you help me with Python?};
@AI:{Of course! I'd be happy to help with Python. What do you need?};
```

#### Simple Lines
```
YOU: Hello, how are you?
AI: I'm doing great, thanks for asking!
YOU: Can you help me with Python?
AI: Of course! I'd be happy to help with Python. What do you need?
```

#### Custom Template
Define your own format using placeholders:
- `${user_label}` - Your custom user label (e.g., "YOU", "Sambodhi")
- `${ai_label}` - Your custom AI label (e.g., "AI", "ChatGPT", "Assistant")
- `${role}` - Raw role: "user" or "assistant"
- `${role_label}` - Automatically picks the appropriate label based on role
- `${content}` - The message content

Example template:
```
[${role_label}] ${content}
```

Output:
```
[YOU] Hello, how are you?
[AI] I'm doing great, thanks for asking!
```

## Design System

The application uses a custom "Vita-style" dark theme with carefully chosen colors:

- **Backgrounds**: Deep navy blues (#020617, #0f172a, #111827)
- **Accent**: Bright blue (#3b82f6) for buttons and highlights
- **Text**: High contrast whites and grays (#e5e7eb, #9ca3af)
- **Status Colors**: Success (green), Error (red), Warning (orange)
- **Spacing**: Consistent 4px-based spacing system (4, 8, 12, 16, 24, 32)

## Architecture

The application follows a multi-page pattern with:

- **Page Manager**: Single window with stackable pages
- **Shared State**: Centralized conversation data and settings
- **Navigation Bar**: Quick access to all pages
- **Responsive Layout**: Scrollable content areas for long conversations

### Key Components

- `ChatExporterApp`: Main application controller
- `ConversationState`: Shared state for messages and settings
- `ChatGPTParser`: HTML parsing and message extraction
- `ExportFormatter`: Format conversation in various styles
- `WelcomePage`, `ImportPage`, `ExportPage`: Individual page implementations
- `NavigationBar`: Top navigation with active page highlighting

## Keyboard Shortcuts

- **Import Page**: Press `Enter` in URL field to fetch conversation
- **Export Page**: (Future) `Ctrl+S` to save file

## Troubleshooting

### "Chrome browser or ChromeDriver not found"
- Install or update Google Chrome browser
- The app will automatically download the correct ChromeDriver version
- Make sure Chrome is installed in the default location

### "Could not fetch the page"
- Verify the ChatGPT link is publicly shareable
- Check your internet connection
- Ensure the link is still valid (not expired)

### "Error parsing the conversation"
- The page structure may have changed
- Make sure you're using a ChatGPT shared link (not a regular chat URL)
- Try the link in your browser first to verify it works

### Only a few messages captured
- This should no longer happen! The app now uses progressive loading
- If you still see this, please check that Chrome is installed and up to date
- The status bar will show "Loading messages... (X found so far)" during import

## Technical Details

- **Framework**: Tkinter + ttk (Python standard library)
- **Web Automation**: Selenium WebDriver with headless Chrome
- **Progressive Loading**: Automatic scrolling to load all messages (handles 200+ message conversations)
- **HTML Parsing**: BeautifulSoup4
- **Threading**: Background threads for non-blocking network operations
- **File I/O**: Standard Python file operations with UTF-8 encoding

## Privacy & Security

- ✅ All processing happens **locally** on your machine
- ✅ No data is sent to external servers (except fetching the public ChatGPT link)
- ✅ No analytics or tracking
- ✅ No data storage between sessions
- ✅ Exported files are saved only where you choose

## Future Enhancements

- [ ] Support for other conversation formats (Discord, Slack, etc.)
- [ ] Markdown export with formatting preservation
- [ ] JSON export for programmatic use
- [ ] Batch processing multiple conversations
- [ ] Search and filter messages before export
- [ ] Dark/light theme toggle
- [ ] macOS and Linux native styling

## License

MIT License - feel free to use, modify, and distribute.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Version History

### v0.1 (Current)
- Initial release
- ChatGPT shared link import
- Three export formats
- Custom label support
- Dark theme UI
- Live preview

---

**Note**: This is a local-only application. Your conversations remain private and are never stored or transmitted except for the initial fetch from the public ChatGPT share link.
