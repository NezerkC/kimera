# ── Tool declarations (reusable across all providers) ───────────────
TOOL_DECLARATIONS = [
    {
        "name": "manage_skills",
        "description": "Manages JARVIS skills (habilidades). Allows listing, installing, updating, or removing skills from GitHub.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "description": "The action to perform: 'list', 'install', 'update', or 'remove'",
                    "enum": ["list", "install", "update", "remove"]
                },
                "github_repo": {
                    "type": "STRING",
                    "description": "The GitHub repository to install (e.g. 'owner/repo' or URL). Required if action is 'install'."
                },
                "skill_name": {
                    "type": "STRING",
                    "description": "The name of the skill to update or remove. Required if action is 'update' or 'remove'."
                }
            },
            "required": ["action"]
        }
    },
    {
        "name": "email_read",
        "description": "Reads emails from the user's Gmail account.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "max_results": {"type": "INTEGER", "description": "Maximum number of emails to read (default: 5)"},
                "query": {"type": "STRING", "description": "Search query for filtering emails (e.g. 'is:unread', 'from:boss@company.com')"}
            },
            "required": []
        }
    },
    {
        "name": "email_send",
        "description": "Sends an email using the user's Gmail account.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "to": {"type": "STRING", "description": "Recipient email address"},
                "subject": {"type": "STRING", "description": "Subject of the email"},
                "body": {"type": "STRING", "description": "Body content of the email"}
            },
            "required": ["to", "subject", "body"]
        }
    },
    {
        "name": "search_documents",
        "description": "Searches the personal document database (RAG) for information. Use this when the user asks about their own documents, files, or previously indexed information.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "The search query"},
                "n_results": {"type": "INTEGER", "description": "Number of results to return (default: 5)"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "index_document",
        "description": "Indexes a document or directory into the personal RAG database for future semantic search.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "path": {"type": "STRING", "description": "Absolute path to the file or directory to index"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "open_app",
        "description": (
            "Opens any application on the computer. "
            "Use this whenever the user asks to open, launch, or start any app, "
            "website, or program. Always call this tool — never just say you opened it."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "app_name": {
                    "type": "STRING",
                    "description": "Exact name of the application (e.g. 'WhatsApp', 'Chrome', 'Spotify')"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "web_search",
        "description": "Searches the web for any information.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query":  {"type": "STRING", "description": "Search query"},
                "mode":   {"type": "STRING", "description": "search (default) or compare"},
                "items":  {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Items to compare"},
                "aspect": {"type": "STRING", "description": "price | specs | reviews"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "weather_report",
        "description": "Gives the weather report to user",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "city": {"type": "STRING", "description": "City name"}
            },
            "required": ["city"]
        }
    },
    {
        "name": "send_message",
        "description": "Sends a text message via WhatsApp, Telegram, or other messaging platform.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "receiver":     {"type": "STRING", "description": "Recipient contact name"},
                "message_text": {"type": "STRING", "description": "The message to send"},
                "platform":     {"type": "STRING", "description": "Platform: WhatsApp, Telegram, etc."}
            },
            "required": ["receiver", "message_text", "platform"]
        }
    },
    {
        "name": "reminder",
        "description": "Sets a timed reminder using Task Scheduler.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "date":    {"type": "STRING", "description": "Date in YYYY-MM-DD format"},
                "time":    {"type": "STRING", "description": "Time in HH:MM format (24h)"},
                "message": {"type": "STRING", "description": "Reminder message text"}
            },
            "required": ["date", "time", "message"]
        }
    },
    {
        "name": "youtube_video",
        "description": (
            "Controls YouTube. Use for: playing videos, summarizing a video's content, "
            "getting video info, or showing trending videos."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "play | summarize | get_info | trending (default: play)"},
                "query":  {"type": "STRING", "description": "Search query for play action"},
                "save":   {"type": "BOOLEAN", "description": "Save summary to Notepad (summarize only)"},
                "region": {"type": "STRING", "description": "Country code for trending e.g. TR, US"},
                "url":    {"type": "STRING", "description": "Video URL for get_info action"},
            },
            "required": []
        }
    },
    {
        "name": "screen_process",
        "description": (
            "Captures and analyzes the screen or webcam image. "
            "MUST be called when user asks what is on screen, what you see, "
            "analyze my screen, look at camera, etc. "
            "You have NO visual ability without this tool. "
            "After calling this tool, stay SILENT — the vision module speaks directly."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "angle": {"type": "STRING", "description": "'screen' to capture display, 'camera' for webcam. Default: 'screen'"},
                "text":  {"type": "STRING", "description": "The question or instruction about the captured image"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "computer_settings",
        "description": (
            "Controls the computer: volume, brightness, window management, keyboard shortcuts, "
            "typing text on screen, closing apps, fullscreen, dark mode, WiFi, restart, shutdown, "
            "scrolling, tab management, zoom, screenshots, lock screen, refresh/reload page. "
            "Use for ANY single computer control command. NEVER route to agent_task."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "The action to perform"},
                "description": {"type": "STRING", "description": "Natural language description of what to do"},
                "value":       {"type": "STRING", "description": "Optional value: volume level, text to type, etc."}
            },
            "required": []
        }
    },
    {
        "name": "browser_control",
        "description": (
            "Controls any web browser. Use for: opening websites, searching the web, "
            "clicking elements, filling forms, scrolling, screenshots, navigation, any web-based task. "
            "Always pass the 'browser' parameter when the user specifies a browser (e.g. 'open in Edge', "
            "'use Firefox', 'open Chrome'). Multiple browsers can run simultaneously."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "go_to | search | click | type | scroll | fill_form | smart_click | smart_type | get_text | get_url | press | new_tab | close_tab | screenshot | back | forward | reload | switch | list_browsers | close | close_all"},
                "browser":     {"type": "STRING", "description": "Target browser: chrome | edge | firefox | opera | operagx | brave | vivaldi | safari. Omit to use the currently active browser."},
                "url":         {"type": "STRING", "description": "URL for go_to / new_tab action"},
                "query":       {"type": "STRING", "description": "Search query for search action"},
                "engine":      {"type": "STRING", "description": "Search engine: google | bing | duckduckgo | yandex (default: google)"},
                "selector":    {"type": "STRING", "description": "CSS selector for click/type"},
                "text":        {"type": "STRING", "description": "Text to click or type"},
                "description": {"type": "STRING", "description": "Element description for smart_click/smart_type"},
                "direction":   {"type": "STRING", "description": "up | down for scroll"},
                "amount":      {"type": "INTEGER", "description": "Scroll amount in pixels (default: 500)"},
                "key":         {"type": "STRING", "description": "Key name for press action (e.g. Enter, Escape, F5)"},
                "path":        {"type": "STRING", "description": "Save path for screenshot"},
                "incognito":   {"type": "BOOLEAN", "description": "Open in private/incognito mode"},
                "clear_first": {"type": "BOOLEAN", "description": "Clear field before typing (default: true)"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "file_controller",
        "description": "Manages files and folders: list, create, delete, move, copy, rename, read, write, find, disk usage.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "list | create_file | create_folder | delete | move | copy | rename | read | write | find | largest | disk_usage | organize_desktop | info"},
                "path":        {"type": "STRING", "description": "File/folder path or shortcut: desktop, downloads, documents, home"},
                "destination": {"type": "STRING", "description": "Destination path for move/copy"},
                "new_name":    {"type": "STRING", "description": "New name for rename"},
                "content":     {"type": "STRING", "description": "Content for create_file/write"},
                "name":        {"type": "STRING", "description": "File name to search for"},
                "extension":   {"type": "STRING", "description": "File extension to search (e.g. .pdf)"},
                "count":       {"type": "INTEGER", "description": "Number of results for largest"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "desktop_control",
        "description": "Controls the desktop: wallpaper, organize, clean, list, stats.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "wallpaper | wallpaper_url | organize | clean | list | stats | task"},
                "path":   {"type": "STRING", "description": "Image path for wallpaper"},
                "url":    {"type": "STRING", "description": "Image URL for wallpaper_url"},
                "mode":   {"type": "STRING", "description": "by_type or by_date for organize"},
                "task":   {"type": "STRING", "description": "Natural language desktop task"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "code_helper",
        "description": "Writes, edits, explains, runs, or builds code files.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "write | edit | explain | run | build | auto (default: auto)"},
                "description": {"type": "STRING", "description": "What the code should do or what change to make"},
                "language":    {"type": "STRING", "description": "Programming language (default: python)"},
                "output_path": {"type": "STRING", "description": "Where to save the file"},
                "file_path":   {"type": "STRING", "description": "Path to existing file for edit/explain/run/build"},
                "code":        {"type": "STRING", "description": "Raw code string for explain"},
                "args":        {"type": "STRING", "description": "CLI arguments for run/build"},
                "timeout":     {"type": "INTEGER", "description": "Execution timeout in seconds (default: 30)"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "dev_agent",
        "description": "Builds complete multi-file projects from scratch: plans, writes files, installs deps, opens VSCode, runs and fixes errors.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "description":  {"type": "STRING", "description": "What the project should do"},
                "language":     {"type": "STRING", "description": "Programming language (default: python)"},
                "project_name": {"type": "STRING", "description": "Optional project folder name"},
                "timeout":      {"type": "INTEGER", "description": "Run timeout in seconds (default: 30)"},
            },
            "required": ["description"]
        }
    },
    {
        "name": "agent_task",
        "description": (
            "Executes complex multi-step tasks requiring multiple different tools. "
            "Examples: 'research X and save to file', 'find and organize files'. "
            "DO NOT use for single commands. NEVER use for Steam/Epic — use game_updater."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "goal":     {"type": "STRING", "description": "Complete description of what to accomplish"},
                "priority": {"type": "STRING", "description": "low | normal | high (default: normal)"}
            },
            "required": ["goal"]
        }
    },
    {
        "name": "computer_control",
        "description": "Direct computer control: type, click, hotkeys, scroll, move mouse, screenshots, find elements on screen.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "type | smart_type | click | double_click | right_click | hotkey | press | scroll | move | copy | paste | screenshot | wait | clear_field | focus_window | screen_find | screen_click | random_data | user_data"},
                "text":        {"type": "STRING", "description": "Text to type or paste"},
                "x":           {"type": "INTEGER", "description": "X coordinate"},
                "y":           {"type": "INTEGER", "description": "Y coordinate"},
                "keys":        {"type": "STRING", "description": "Key combination e.g. 'ctrl+c'"},
                "key":         {"type": "STRING", "description": "Single key e.g. 'enter'"},
                "direction":   {"type": "STRING", "description": "up | down | left | right"},
                "amount":      {"type": "INTEGER", "description": "Scroll amount (default: 3)"},
                "seconds":     {"type": "NUMBER",  "description": "Seconds to wait"},
                "title":       {"type": "STRING",  "description": "Window title for focus_window"},
                "description": {"type": "STRING",  "description": "Element description for screen_find/screen_click"},
                "type":        {"type": "STRING",  "description": "Data type for random_data"},
                "field":       {"type": "STRING",  "description": "Field for user_data: name|email|city"},
                "clear_first": {"type": "BOOLEAN", "description": "Clear field before typing (default: true)"},
                "path":        {"type": "STRING",  "description": "Save path for screenshot"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "game_updater",
        "description": (
            "THE ONLY tool for ANY Steam or Epic Games request. "
            "Use for: installing, downloading, updating games, listing installed games, "
            "checking download status, scheduling updates. "
            "ALWAYS call directly for any Steam/Epic/game request. "
            "NEVER use agent_task, browser_control, or web_search for Steam/Epic."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":    {"type": "STRING",  "description": "update | install | list | download_status | schedule | cancel_schedule | schedule_status (default: update)"},
                "platform":  {"type": "STRING",  "description": "steam | epic | both (default: both)"},
                "game_name": {"type": "STRING",  "description": "Game name (partial match supported)"},
                "app_id":    {"type": "STRING",  "description": "Steam AppID for install (optional)"},
                "hour":      {"type": "INTEGER", "description": "Hour for scheduled update 0-23 (default: 3)"},
                "minute":    {"type": "INTEGER", "description": "Minute for scheduled update 0-59 (default: 0)"},
                "shutdown_when_done": {"type": "BOOLEAN", "description": "Shut down PC when download finishes"},
            },
            "required": []
        }
    },
    {
        "name": "flight_finder",
        "description": "Searches Google Flights and speaks the best options.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "origin":      {"type": "STRING",  "description": "Departure city or airport code"},
                "destination": {"type": "STRING",  "description": "Arrival city or airport code"},
                "date":        {"type": "STRING",  "description": "Departure date (any format)"},
                "return_date": {"type": "STRING",  "description": "Return date for round trips"},
                "passengers":  {"type": "INTEGER", "description": "Number of passengers (default: 1)"},
                "cabin":       {"type": "STRING",  "description": "economy | premium | business | first"},
                "save":        {"type": "BOOLEAN", "description": "Save results to Notepad"},
            },
            "required": ["origin", "destination", "date"]
        }
    },
    {
        "name": "smart_home",
        "description": "Control smart home devices via Home Assistant API. Use for lights, thermostats, switches, and scenes.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "list_devices | turn_on | turn_off | set_temperature | get_status | scene"},
                "device": {"type": "STRING", "description": "Device name or entity ID"},
                "value": {"type": "STRING", "description": "Value for set_temperature (e.g. '22')"},
                "scene": {"type": "STRING", "description": "Scene name for scene action"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "git_operation",
        "description": "Perform Git operations: status, commit, push, pull, branch, log, diff, clone, add, checkout, merge.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "status | commit | push | pull | branch | log | diff | clone | add | checkout | merge"},
                "path": {"type": "STRING", "description": "Repository path (default: current project)"},
                "message": {"type": "STRING", "description": "Commit message"},
                "branch": {"type": "STRING", "description": "Branch name"},
                "url": {"type": "STRING", "description": "Repository URL for clone"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "docker_control",
        "description": "Control Docker containers: list, start, stop, logs, compose.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "list | start | stop | restart | logs | compose_up | compose_down | stats"},
                "container": {"type": "STRING", "description": "Container name or ID"},
                "compose_file": {"type": "STRING", "description": "Path to docker-compose.yml"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "database_query",
        "description": "Execute SQL queries on configured databases (PostgreSQL or MySQL).",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "connection": {"type": "STRING", "description": "Connection name from config (e.g. 'local_postgres', 'project_db')"},
                "query": {"type": "STRING", "description": "SQL query to execute"}
            },
            "required": ["connection", "query"]
        }
    },
    {
        "name": "play_music",
        "description": "Control Spotify music playback: play, pause, next, previous, search, playlist, volume, and info.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "play | pause | next | previous | search | playlist | volume | info"},
                "query": {"type": "STRING", "description": "Song/artist/playlist name for search/play action"},
                "volume": {"type": "INTEGER", "description": "Volume level 0-100 for volume action"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "generate_image",
        "description": "Generate an image from a text description using AI. Supports local SD, Gemini, or DALL-E via OpenRouter.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "prompt": {"type": "STRING", "description": "Detailed description of the image to generate"},
                "style": {"type": "STRING", "description": "Art style: realistic | anime | cyberpunk | oil_painting | watercolor | pixel_art"},
                "size": {"type": "STRING", "description": "Image size: 512x512 | 1024x1024 | 1024x768 (default: 1024x1024)"},
                "save": {"type": "BOOLEAN", "description": "Save to desktop (default: true)"},
                "count": {"type": "INTEGER", "description": "Number of images (default: 1, max: 4)"},
                "backend": {"type": "STRING", "description": "Generation backend: local | gemini | openai (default: auto — tries local first)"}
            },
            "required": ["prompt"]
        }
    },
    {
        "name": "calendar_list_events",
        "description": "List upcoming events from your Google Calendar.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "max_results": {"type": "INTEGER", "description": "Max events to return (default: 10)"},
                "days_ahead": {"type": "INTEGER", "description": "How many days ahead to look (default: 7)"}
            },
            "required": []
        }
    },
    {
        "name": "calendar_create_event",
        "description": "Create a new event in your Google Calendar.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "summary": {"type": "STRING", "description": "Event title"},
                "description": {"type": "STRING", "description": "Event description"},
                "date": {"type": "STRING", "description": "Date YYYY-MM-DD"},
                "time": {"type": "STRING", "description": "Time HH:MM (24h format, default: 12:00)"},
                "duration_minutes": {"type": "INTEGER", "description": "Duration in minutes (default: 60)"},
                "attendees": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Email addresses of attendees"}
            },
            "required": ["summary", "date"]
        }
    },
    {
        "name": "shutdown_jarvis",
        "description": (
            "Shuts down the assistant completely. "
            "Call this when the user expresses intent to end the conversation, "
            "close the assistant, say goodbye, or stop Jarvis. "
            "The user can say this in ANY language."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {},
        }
    },
    {
    "name": "file_processor",
    "description": (
        "Processes any file that the user has uploaded or dropped onto the interface. "
        "Use this when the user refers to an uploaded file and wants an action on it. "
        "Supports: images (describe/ocr/resize/compress/convert), "
        "PDFs (summarize/extract_text/to_word), "
        "Word docs & text files (summarize/fix/reformat/translate), "
        "CSV/Excel (analyze/stats/filter/sort/convert), "
        "JSON/XML (validate/format/analyze), "
        "code files (explain/review/fix/optimize/run/document/test), "
        "audio (transcribe/trim/convert/info), "
        "video (trim/extract_audio/extract_frame/compress/transcribe/info), "
        "archives (list/extract), "
        "presentations (summarize/extract_text). "
        "ALWAYS call this tool when a file has been uploaded and the user gives a command about it. "
        "If the user's command is ambiguous, pick the most logical action for that file type."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "file_path": {
                "type": "STRING",
                "description": "Full path to the uploaded file. Leave empty to use the currently uploaded file."
            },
            "action": {
                "type": "STRING",
                "description": (
                    "What to do with the file. Examples by type:\n"
                    "image: describe | ocr | resize | compress | convert | info\n"
                    "pdf: summarize | extract_text | to_word | info\n"
                    "docx/txt: summarize | fix | reformat | translate_hint | word_count | to_bullet\n"
                    "csv/excel: analyze | stats | filter | sort | convert | info\n"
                    "json: validate | format | analyze | to_csv\n"
                    "code: explain | review | fix | optimize | run | document | test\n"
                    "audio: transcribe | trim | convert | info\n"
                    "video: trim | extract_audio | extract_frame | compress | transcribe | info | convert\n"
                    "archive: list | extract\n"
                    "pptx: summarize | extract_text | analyze"
                )
            },
            "instruction": {
                "type": "STRING",
                "description": "Free-form instruction if action doesn't cover it. E.g. 'translate this to Turkish', 'find all email addresses'"
            },
            "format": {
                "type": "STRING",
                "description": "Target format for conversion. E.g. 'mp3', 'pdf', 'csv', 'png'"
            },
            "width":     {"type": "INTEGER", "description": "Target width for image resize"},
            "height":    {"type": "INTEGER", "description": "Target height for image resize"},
            "scale":     {"type": "NUMBER",  "description": "Scale factor for image resize (e.g. 0.5)"},
            "quality":   {"type": "INTEGER", "description": "Quality 1-100 for image/video compress"},
            "start":     {"type": "STRING",  "description": "Start time for trim: seconds or HH:MM:SS"},
            "end":       {"type": "STRING",  "description": "End time for trim: seconds or HH:MM:SS"},
            "timestamp": {"type": "STRING",  "description": "Timestamp for video frame extraction HH:MM:SS"},
            "column":    {"type": "STRING",  "description": "Column name for CSV filter/sort"},
            "value":     {"type": "STRING",  "description": "Filter value for CSV filter"},
            "condition": {"type": "STRING",  "description": "Filter condition: equals|contains|gt|lt"},
            "ascending": {"type": "BOOLEAN", "description": "Sort order for CSV sort (default: true)"},
            "save":      {"type": "BOOLEAN", "description": "Save result to file (default: true)"},
            "destination": {"type": "STRING", "description": "Output folder for archive extract"},
        },
        "required": []
    }
},
    {
        "name": "save_memory",
        "description": (
            "Save an important personal fact about the user to long-term memory. "
            "Call this silently whenever the user reveals something worth remembering: "
            "name, age, city, job, preferences, hobbies, relationships, projects, or future plans. "
            "Do NOT call for: weather, reminders, searches, or one-time commands. "
            "Do NOT announce that you are saving — just call it silently. "
            "Values must be in English regardless of the conversation language."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {
                    "type": "STRING",
                    "description": (
                        "identity — name, age, birthday, city, job, language, nationality | "
                        "preferences — favorite food/color/music/film/game/sport, hobbies | "
                        "projects — active projects, goals, things being built | "
                        "relationships — friends, family, partner, colleagues | "
                        "wishes — future plans, things to buy, travel dreams | "
                        "notes — habits, schedule, anything else worth remembering"
                    )
                },
                "key":   {"type": "STRING", "description": "Short snake_case key (e.g. name, favorite_food, sister_name)"},
                "value": {"type": "STRING", "description": "Concise value in English (e.g. Ana, pizza, older sister)"},
            },
            "required": ["category", "key", "value"]
        }
    },
    {
        "name": "process_with_openrouter",
        "description": (
            "Routes the user's request through an OpenRouter model for intelligent processing. "
            "Use when the current provider is OpenRouter or when the user specifically "
            "requests an OpenRouter model. Provides access to Llama, Gemma, Qwen, DeepSeek, "
            "and other models. The response will be spoken back to the user."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "prompt": {
                    "type": "STRING",
                    "description": "The user's complete request or question to send to OpenRouter"
                }
            },
            "required": ["prompt"]
        }
    },
    {
        "name": "terminal_control",
        "description": (
            "Executes a command in the system terminal (PowerShell on Windows, Bash on Linux/Mac). "
            "Use this to launch applications via command line, start services like Ollama, "
            "run Python scripts, manage environments, or execute any system command requested by the user."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "command": {
                    "type": "STRING",
                    "description": "The terminal command to execute"
                },
                "timeout": {
                    "type": "INTEGER",
                    "description": "Timeout in seconds (default: 60)"
                }
            },
            "required": ["command"]
        }
    },
    {
        "name": "manage_skills",
        "description": "Manages JARVIS skills (habilidades). Allows listing, installing, updating, or removing skills.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "description": "The action to perform: 'list', 'install', 'update', or 'remove'",
                    "enum": ["list", "install", "update", "remove"]
                },
                "github_repo": {
                    "type": "STRING",
                    "description": "The GitHub repository to install (e.g. 'owner/repo' or URL). Required if action is 'install'."
                },
                "skill_name": {
                    "type": "STRING",
                    "description": "The name of the skill to update or remove. Required if action is 'update' or 'remove'."
                }
            },
            "required": ["action"]
        }
    },
    {
        "name": "search_knowledge",
        "description": "Searches the knowledge-space collection for technical articles, concepts, and reference material across 26 domains (programming, AI, math, science, history, etc.). Use this when the user asks about technical concepts, how things work, or wants reference information.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "The search query for technical knowledge"},
                "n_results": {"type": "INTEGER", "description": "Number of results to return (default: 5)"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "install_knowledge_repo",
        "description": "Downloads a GitHub repository and indexes all its markdown files into the knowledge-space RAG collection for semantic search. Use this to install new knowledge bases.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "github_repo": {"type": "STRING", "description": "GitHub repository in 'owner/repo' format (e.g. 'AnastasiyaW/knowledge-space')"},
                "subdir": {"type": "STRING", "description": "Optional subdirectory within the repo to index (e.g. 'articles')"}
            },
            "required": ["github_repo"]
        }
    },
    {
        "name": "search_skill_md",
        "description": "Searches the SKILL.md skill library for agentic capabilities, domain expertise, and reusable skill patterns. Use this when the user asks about specific skills, capabilities, or when you need specialized knowledge from the skill ecosystem.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "The search query for skills (e.g. 'python testing', 'react patterns', 'security')"},
                "n_results": {"type": "INTEGER", "description": "Number of results to return (default: 5)"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "install_skill_md_repo",
        "description": "Downloads a SKILL.md-style GitHub repository and indexes all its skills into the skill library for semantic search. Supports the garri333/Skills ecosystem.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "github_repo": {"type": "STRING", "description": "GitHub repository in 'owner/repo' format (e.g. 'garri333/Skills', 'javiertarazon/agente-copilot')"}
            },
            "required": ["github_repo"]
        }
    },
    {
        "name": "brain_note",
        "description": "Write or update a note in the Digital Brain. 7 types: vision, capture, daily, knowledge, wisdom, assets, projects. Stores persistent wiki-structured memory. Use note_id to update existing.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "collection": {
                    "type": "STRING",
                    "description": "vision | capture | daily | knowledge | wisdom | assets | projects",
                    "enum": ["vision", "capture", "daily", "knowledge", "wisdom", "assets", "projects"]
                },
                "title": {"type": "STRING", "description": "Note title"},
                "content": {"type": "STRING", "description": "Note content"},
                "tags": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Optional tags"},
                "note_id": {"type": "STRING", "description": "Existing note ID to update. Omit to create new."}
            },
            "required": ["collection", "title", "content"]
        }
    },
    {
        "name": "brain_read",
        "description": "Read notes from the Digital Brain. Specify a collection (or 'all') and optionally a note_id.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "collection": {
                    "type": "STRING",
                    "description": "vision | capture | daily | knowledge | wisdom | assets | projects | all",
                    "enum": ["vision", "capture", "daily", "knowledge", "wisdom", "assets", "projects", "all"]
                },
                "note_id": {"type": "STRING", "description": "Specific note ID (optional)"},
                "limit": {"type": "INTEGER", "description": "Max notes (default: 10)"}
            },
            "required": ["collection"]
        }
    },
    {
        "name": "brain_delete",
        "description": "Delete a note from the Digital Brain by its ID.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "collection": {
                    "type": "STRING",
                    "description": "The collection",
                    "enum": ["vision", "capture", "daily", "knowledge", "wisdom", "assets", "projects"]
                },
                "note_id": {"type": "STRING", "description": "The note ID to delete"}
            },
            "required": ["collection", "note_id"]
        }
    },
    {
        "name": "brain_search",
        "description": "Search across ALL Digital Brain collections by keyword. Use to find notes when collection is unknown.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "Search terms"},
                "n_results": {"type": "INTEGER", "description": "Results count (default: 8)"}
            },
            "required": ["query"]
        }
    },
]

