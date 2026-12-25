# JARVIS · Windows developer preview

A small floating Windows 11 companion with local reminders, push-to-talk, chat and filename search. This is a development build for personal testing. Keep the entire dist/Jarvis directory together and launch Jarvis.exe. It starts above the taskbar. No Python installation is required for that build.

## First five minutes

1. Drag the robot to move it. Click for Commands, double-click for Wellness or right-click for a menu. The tray menu restores the robot after hiding or enabling click-through. Closing the dashboard leaves the companion running. Use Quit JARVIS to exit.
2. On Wellness, choose Preview to test a bubble. Use + and − to adjust active minutes. Zero disables a reminder. Water starts at 45 and breaks at 60. These are preferences, not medical advice.
3. Try “Remind me to stretch in 10 minutes”, “Remind me to call at 7 pm”, “timer 30 seconds”, “start focus”, “status”, “open calculator” or “open notepad”. A clock time means its next local occurrence. Cancel from Upcoming. Focus lasts 25 minutes and defers wellness nudges.
4. Choose a Whisper model in Models. Press **Ctrl+Alt+F** to start recording and press it again to run the command. You can also hold the middle mouse button over JARVIS or use Hold mic in Commands. Audio capture ends after 30 seconds. Check registered shortcuts in Settings.
5. Say “Jarvis, find report” or “search for budget PDF”. JARVIS checks filenames in Documents, Downloads and Desktop by default. Use Settings to restrict the search to one folder. Commands shows numbered matches. Say “open result one” or “show folder two”. Search stops after 100 results or about 20 seconds. Unrecognized file types open their containing folder.
6. Ctrl+Alt+J opens Commands, Ctrl+Alt+H toggles visibility and Ctrl+Alt+D pauses or resumes reminders for one hour.

## Live conversation

Select a local chat model and Whisper in Models. Click **Commands → Live**, hold the desktop microphone, or use **Ctrl+Alt+L**. Speak normally and pause. JARVIS sends each spoken turn to Whisper locally, then sends the transcript to the selected local chat model. Speech output uses the English voice in [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) v1.0 through [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models). The voice is bundled in the Windows build. This works independently of the standard read-aloud setting.

- A pause of about 640 ms ends a turn. The 30-second capture window rolls over while waiting. Microphone input pauses during processing and speech, then resumes automatically. This is hands-free turn-taking. Speech recognition and generation can take several seconds, especially when loading models.
- The conversation uses the short local chat history. Spoken turns in Live cannot invoke desktop actions. Use the separate command or dictation modes for those.
- Click the red stop button or End Live, press Ctrl+Alt+L, or say “stop listening” during a listening turn. Closing the dashboard keeps Live running. Hiding JARVIS ends it. Avoid private background conversations during a session.
- Kokoro reads English prose. Unfamiliar names and abbreviations may be skipped. Spoken replies are kept short. The local speech engine uses an int8 ONNX export with the US English lexicon. The model license ships with the runtime.

## Voice control

Enable **Settings → Voice & privacy → Voice mouse and keyboard control**. Focus your target app and use Ctrl+Alt+F twice for each spoken action. JARVIS checks the active window again when transcription finishes. Keep the pointer inside the target for clicks and scrolling. Microphone controls inside JARVIS are for other commands. Voice input may be misunderstood. Commands run immediately, so avoid sensitive fields and irreversible actions.

| Example | Effect |
| --- | --- |
| Move right 80 | Move the pointer by 80 pixels. Directions include left, right, up and down. |
| Scroll down 3 | Scroll up or down by 1 to 10 steps. |
| Click, double click, right click | Perform one mouse gesture. |
| Press tab, press left arrow | Press a navigation key. Escape, space, page up, page down, home and end also work. |
| Copy, paste, select all, undo, save | Send the corresponding Ctrl shortcut. |
| Type Hello | Insert the recognized text including any punctuation. |

Only recognized input commands can drive the desktop. No model output runs as code. Unmatched requests can still go to the configured chat model. Desktop input is disabled by default and Windows may block it for elevated applications.

## Floating controls

- The microphone starts a command, just like **Ctrl+Alt+F**. Speak and press the same button or shortcut again to run it.
- The keyboard starts literal dictation, just like **Ctrl+Alt+T**. First click a text field in another app. Press once to record and again to insert the transcript. Dictation types spoken words including command names. This explicit action works independently of the optional voice mouse and keyboard switch. Keep the same window active until insertion finishes.
- The three dots open quick actions. Use the tray to restore the robot if you deliberately hide it or enable click-through.
- **Always on top** takes priority over fullscreen hiding. Minimizing or closing the dashboard leaves the floating controls available. Exclusive fullscreen and protected Windows desktops can prevent overlays.

## Desktop pet

The Qt Quick renderer uses the supplied `armor.png` for the jointed helmet, chest and limbs. It draws the animated face and gestures separately. Keep the original image dimensions and layout because the artwork is mapped by pixel coordinates. The tray uses `buddy.png`. Use **Settings → Pet animations** to select a move, replay it or play all 40 moves and six extra reactions. Toggling **Pet animations** off freezes the motion while keeping state changes visible.

- Move the pointer back and forth across the helmet without pressing to get a heart reaction. Click the sidebar robot to dance.
- Drag the robot to fire its jets and release to land. Lock position prevents movement. Enable **Short walks when idle** to let it take a few steps and return. A hover interrupts its walk.
- The pet blinks and looks toward a nearby cursor. Only its direction is used, without storing pointer positions. Five minutes of inactivity puts it to sleep.
- Watch the visor during speech, the magnifying glass during search, the tablet during downloads, and the bottle during water reminders. A progress label below the feet shows download percentage. The animation is independent of any model download.

A running instance locks the local database. Quit it from the tray before starting a different build. If the main executable is open during packaging, the build script uses dist/preview/Jarvis to avoid interrupting your session.

## Hugging Face model picker

Open **Models**, choose Qwen3 4B or Qwen3 1.7B, or type a public repository ID such as `Qwen/Qwen3-4B-GGUF`. Click **List GGUFs** to request metadata. Choose a GGUF by filename and size, then click **Download**. Q4_K_M is listed first where available. File size is the transfer size. RAM needs and llama.cpp architecture support vary by model.

The picker contacts Hugging Face only on request. It sends the repository and file request, without chat, local file data or login credentials. It excludes split shards, common auxiliary files and entries without a published SHA-256. Gated and private models require authorized manual access and **Import GGUF**. Use only sources and licenses you trust.

The download uses the selected repository revision and checks free disk space, GGUF header, byte count and SHA-256 before installation. **Stop** cancels a transfer and discards its partial file. Retrying starts over. The desktop and reminders remain active during a transfer. Chat, file search and transcription share a single background job slot with downloads.

JARVIS selects the verified file for your next chat. Use **Local models → Use model** to switch later or **Open folder** to inspect `%LOCALAPPDATA%\Jarvis\models`. File names include a short hash to avoid conflicts. Existing verified downloads are reused. Importing external GGUF files still works without copying them.

## Optional offline AI

With a trusted GGUF file, select Models → Import GGUF. The bundled CPU llama.cpp worker starts when a question needs it. It listens on loopback with a temporary credential. It unloads after 10 minutes idle by default. For local Ollama instead, disable cloud features on your Ollama server and use Check Ollama. JARVIS filters known remote entries. Only connect to a trusted local installation.

To fetch the selected [Qwen3 4B Q4_K_M](https://huggingface.co/Qwen/Qwen3-4B-GGUF) and [Whisper Small](https://huggingface.co/ggerganov/whisper.cpp) files, run the following from the project folder in PowerShell. The script uses HTTPS and verifies pinned SHA-256 values. Both downloads together use about 3 GB. Choose -Model Chat or -Model Voice for just one.

    .\models.ps1 -Model Both

In Models, import the GGUF and select the Whisper .bin from %LOCALAPPDATA%\Jarvis\models. Hold the mic for up to 30 seconds, release to execute the recognized command immediately. A compatible 16 kHz mono microphone and Windows mic permission are needed. Read replies aloud is optional and uses installed system voices.

Built-in commands are parsed locally. Model output is plain text and cannot invoke tools. General chat uses a short in-memory history. Speech uses temporary audio and transcript files during transcription. Settings, chosen paths, reminders and daily active time are stored in an unencrypted SQLite database in %LOCALAPPDATA%\Jarvis. Keep private content out of reminder titles. Only choose trusted model files.

## Develop and test

Windows 11 x64, uv, PowerShell and Windows curl are required. Use the project root.

    uv sync --locked
    .\runtime.ps1
    .\kokoro.ps1
    uv run run.py

The optional kokoro.ps1 script downloads a 132 MB release archive and verifies its SHA-256 before extraction. The Windows build runs this step if needed and checks synthesis without opening the microphone or speakers.

runtime.ps1 fetches pinned Windows CPU binaries for llama.cpp and whisper.cpp, verifies the archives and extracts them under runtime. It does not fetch model weights. It is optional for Essentials mode.

    uv format --check
    uv run ruff check .
    uv check
    uv run ty check
    uv run pytest
    uv audit
    .\build.ps1

The direct ty command is the locked fallback for older uv versions that warn about project metadata. The build regenerates dist/Jarvis and performs an offscreen startup test with a temporary database. Optional JARVIS_PREVIEW=1 during pytest saves dashboard images to an existing build directory.

## Preview limits

- This preview covers the common pet gestures. Additional accessories, onboarding, startup integration, installer and code signing are pending.
- Activity is estimated from Windows input idle time. Reading may look idle. Time stops accruing after 60 seconds of inactivity. Five minutes away resets the stretch and eye timers. Wellness intervals restart when the app restarts. Custom reminders persist. Reminders run only while the companion is running.
- Filename search is on demand. Full indexing, advanced filters, recurring custom schedules and rich progress views are pending.
- Verify actual inference speed, speech quality, idle resources, DPI, multi-monitor behavior and keyboard shortcuts on the target machine. The automated tests use synthetic files, simulated model responses and an offscreen desktop.
- Before external redistribution, review third-party license and source obligations, asset rights and packaging. This build is for local development.
