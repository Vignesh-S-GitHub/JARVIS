# JARVIS

A Windows desktop companion for quick actions and wellness reminders. Commands use local rules. Whisper handles optional voice input. Feedback appears briefly above the robot, or beside it near the top edge. There is no chat, speech playback or background listening.

## Use

- Click once to start voice input and again to finish. Ctrl+Alt+F does the same. Ctrl+Alt+T toggles dictation into a focused text field.
- Double-click or press Ctrl+Alt+J for Wellness. Type an action and press Enter, set water, stretch and eye reminders, or start a 25-minute focus timer.
- Right-click for Chrome, YouTube, Settings or Quit. Drag to move. Ctrl+Alt+H toggles visibility. Ctrl+Alt+D pauses or resumes reminders.
- Try “Open Chrome”, “Open Chrome and search for YouTube”, “Search YouTube for piano lessons”, “Find report”, “Open result one”, “Timer 5 minutes” or “Remind me to stretch in 20 minutes”.
- Browser actions prefer Chrome and fall back to the default browser. Web queries go to Google or YouTube. File searches use the selected folder or Desktop, Documents and Downloads. Optional mouse and keyboard commands act immediately when enabled in Settings.

## Development

Use Windows x64, uv and Python 3.15. From PowerShell in the project directory run

```powershell
uv sync --locked
uv run run.py
```

For voice input run `./runtime.ps1` for whisper.cpp and `./models.ps1` for the optional Whisper Small download. Select the .bin file under Settings → Choose Whisper. Existing models can be reused. Settings, reminders and downloaded models live under `%LOCALAPPDATA%/Jarvis`. Voice clips use temporary files during transcription.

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
