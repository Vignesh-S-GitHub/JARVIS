# JARVIS

A Windows desktop companion for quick actions and wellness reminders. Commands use local rules. Whisper handles optional voice input. Feedback appears briefly above the robot, or beside it near the top edge. There is no chat, speech playback or background listening.

## Use

- Click once to start voice input and again to finish. Ctrl+Alt+F does the same. Ctrl+Alt+T toggles dictation into a focused text field.
- Double-click or press Ctrl+Alt+J for Wellness. Type an action and press Enter, set water, stretch and eye reminders, or start a 25-minute focus timer.
- Right-click for Voice command, Model Manager, Wellness or Settings. Drag to move. Ctrl+Alt+H toggles visibility. Ctrl+Alt+D pauses or resumes reminders.
- Try “Open Chrome”, “Open Chrome and search for YouTube”, “Search YouTube for piano lessons”, “Find report”, “Open result one”, “Timer 5 minutes” or “Remind me to stretch in 20 minutes”.
- Browser actions prefer Chrome and fall back to the default browser. Web queries go to Google or YouTube. File searches use the selected folder or Desktop, Documents and Downloads. Enable mouse and keyboard commands in Settings. Review input and dictation before confirming. For a click or scroll, keep the pointer still and approve using the keyboard.

## Follow-up commands

- Say “Open YouTube and search for MrBeast channel”, then “Play the latest video”. Or say “Open YouTube, search for MrBeast channel and play a full video”. Use an exact YouTube handle for best results. JARVIS remembers the handle for two minutes. It checks the public Videos page for the first regular watch link and falls back to the Videos tab if no link is available. Playback depends on browser autoplay and account restrictions.
- Say “Open Notepad”. With the document focused, use Ctrl+Alt+F and say “Write the word hello” or “Write Python code for Hello World”. Short literal input and this example work without a model. For other drafts, such as “Write a Python function to add two numbers”, select a model first. JARVIS previews the proposed text and checks the window and editor again before typing. Selected text can be replaced if you approve. JARVIS never runs or saves the draft. Use Ctrl+Alt+T for literal dictation.
- Windows uses jarvis.ico for the executable, taskbar, and tray. The vector artwork is in src/jarvis/jarvis.svg. The desktop robot uses separate artwork.

## Focus and speed

Enable **Voice mouse and keyboard control** for VS Code. Click in the document before pressing Ctrl+Alt+F. The listening bubble names a recognized editor. Say “Where am I?” to check detection. JARVIS checks the foreground window and Windows accessibility information locally. It does not send screenshots, filenames or document contents to the model. The app name and inferred language can guide local drafts. API mode shows the request for review.

“Write a program for Hello World” uses a built-in template. In a recognized editor JARVIS uses the file extension, with Python as the fallback. Mention a language to override it. More complex drafts need a model. Check the preview before approving. Switching focus or files can cancel insertion. VS Code terminals, search fields and unsupported editors are not draft targets. Generic mouse and keyboard commands still require confirmation.

Whisper begins loading as soon as recording starts. **Fast English commands** is on by default. Disable it under Settings for automatic language detection and more thorough decoding. Ctrl+Alt+T dictation retains automatic language detection. Fast decoding can trade accuracy for speed.

## Model Manager

Direct commands work without a language model. Try “Can you launch VS Code?”, “Open a new tab”, “Open Chrome and search YouTube”, then “Search on A2D”. JARVIS opens search URLs in the browser. It uses the active window title to recognize YouTube and remembers a recent YouTube action for two minutes. Say “search Google for …” to choose Google explicitly.

- **Local** selects a GGUF from %LOCALAPPDATA%/Jarvis/models. Choose an existing file and click Use local, or enter a public Hugging Face owner/repository ID and click Find files. Select a single GGUF and approve Download to install and activate it. Downloads use a pinned revision and check size, GGUF header and SHA-256. Only use trusted publishers. Integrity checks cannot establish that a model is safe or compatible. Suggestions estimate CPU inference suitability from installed and free RAM. For low latency try a smaller instruct model.
- **API** supports OpenAI or Groq. Enter a chat completions model ID available to your account and a session key. This sends the command text and action instructions only after you confirm. Provider policies and charges apply. The key is kept in memory and must be re-entered after restarting. Choose Local to disconnect.
- Whisper handles microphone input separately in Settings. Direct actions run first. An unmatched request can use the selected model to propose one named app, web or YouTube search, or local filename search. The local runtime loads on demand, which can take several seconds. Each model proposal requires approval. The model has no shell, keyboard, file editing or screen access.
- Recognized direct launches, timers, reminders and searches run immediately. Web searches send queries to the chosen website. Supported apps include Notepad, Calculator, Paint, File Explorer, Task Manager and VS Code at standard Windows install locations. The launcher does not execute arbitrary paths or arguments. Destructive operations are unsupported. Approved clicks, typing or shortcuts can affect existing content in the target application. Check focus and selected text before approving.

## Development

Use Windows x64, uv and Python 3.15. From PowerShell in the project directory run

```powershell
uv sync --locked
uv run run.py
```

For voice input run `./runtime.ps1` for whisper.cpp and llama.cpp and `./models.ps1` for the optional Whisper Small download. Select the .bin file under Settings → Choose Whisper. Existing models can be reused. Settings, reminders and downloaded models live under `%LOCALAPPDATA%/Jarvis`. Whisper receives audio through a local pipe. JARVIS does not save a recording.

## Check and package

```powershell
uv format --check
uv run ruff check .
uv run ty check
uv run pytest
uv audit
./build.ps1
```

Run runtime.ps1 before packaging. The build checks startup offscreen and produces dist/Jarvis/Jarvis.exe (under dist/preview when JARVIS is running). Keep its supporting folders alongside the executable.
