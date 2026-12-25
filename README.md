# JARVIS Mini · Windows developer preview

A small floating Windows 11 companion with local reminders, push-to-talk, chat and filename search. This is a development build for personal testing. Keep the entire dist/JarvisMini directory together and launch JarvisMini.exe. It starts above the taskbar. No Python installation is required for that build.

## First five minutes

1. Drag the robot to move it. Click for chat, double-click for Wellness or right-click for a menu. The tray menu restores the robot after hiding or enabling click-through. Closing the dashboard leaves the companion running. Use Quit JARVIS to exit.
2. On Wellness, choose Preview to test a bubble. Use + and − to adjust active minutes. Zero disables a reminder. Water starts at 45 and breaks at 60. These are preferences, not medical advice.
3. Try “Remind me to stretch in 10 minutes”, “Remind me to call at 7 pm”, “timer 30 seconds”, “start focus”, “status”, “open calculator” or “open notepad”. A clock time means its next local occurrence. Cancel from Upcoming. Focus lasts 25 minutes and defers wellness nudges.
4. In Find files, select one trusted local directory and enter filename words or extensions, e.g. “project pdf”. Search is case-insensitive and limited to 100 matches or about 20 seconds. It skips dot folders and directory junctions. File contents are not indexed. Unrecognized file types open the containing folder. Remove folder access in Settings.
5. Ctrl+Alt+J summons chat, F opens Files, H toggles visibility, D pauses or resumes reminders for one hour. All four use Ctrl+Alt and register only if available. Check Settings for successful registrations.

## Desktop pet

Open **Settings**, enable **Pet animations**, and select a move to play it. **Replay** repeats the selection. **Play all** runs the 40 numbered animations followed by six extra reactions (petting, dance, download, reminder and two gaze directions). **Stop** returns to normal behavior. Recording, dragging and active reminders take priority. Turning motion off holds a still pose.

- Drag the robot for boot thrust and release to land. Enable **Short walks when idle** for a stroll and return. Hover to interrupt a walk.
- Rub the helmet with the pointer for hearts. Click the sidebar robot for a dance. The pet glances toward nearby pointer movement and sleeps after five minutes of inactivity.
- Watch for different gestures during chat, speech, search, downloads and wellness reminders. Named reminders such as “lunch” and “posture” select matching clips. System load refers to sustained CPU usage. The offline reaction indicates a failed network job. Neither requires a background network probe.
- The desktop and dashboard play transparent WebP loops rendered from a jointed 3D model. The supplied `buddy.png` provides surface detail for the helmet, chest and boots. Hands and hidden surfaces are reconstructed. Exhaust follows each boot in flight and fades for ground poses.

The clips are included in the repository. To regenerate them, use PowerShell 7 on Windows and FFmpeg with libwebp_anim from the project root. Run `pwsh -File .\art\render.ps1` for the library or append `-Only fly` for one clip. The script compiles the C# renderer in memory and encodes 256 × 256 frames at 24 fps. Keep frame counts in `art/clips.txt` and `src/jarvis_mini/Robot.js` in sync. Rendering tools are optional for running or packaging JARVIS.

A running instance locks the local database. Quit it from the tray before starting a different build. If the main executable is open during packaging, the build script uses dist/preview/JarvisMini to avoid interrupting your session.

## Hugging Face model picker

Open **Models**, choose Qwen3 4B or Qwen3 1.7B, or type a public repository ID such as `Qwen/Qwen3-4B-GGUF`. Click **Find files** to request metadata. Choose a GGUF by filename and size, then click **Download**. Q4_K_M is listed first where available. File size is the transfer size. RAM needs and llama.cpp architecture support vary by model.

The picker contacts Hugging Face only on request. It sends the repository and file request, without chat, local file data or login credentials. It excludes split shards, common auxiliary files and entries without a published SHA-256. Gated and private models require authorized manual access and **Import GGUF**. Use only sources and licenses you trust.

The download uses the selected repository revision and checks free disk space, GGUF header, byte count and SHA-256 before installation. **Stop** cancels a transfer and discards its partial file. Retrying starts over. The desktop and reminders remain active during a transfer. Chat, file search and transcription share a single background job slot with downloads.

JARVIS selects the verified file for your next chat. Use **Local models → Use model** to switch later or **Open folder** to inspect `%LOCALAPPDATA%\JarvisMini\models`. File names include a short hash to avoid conflicts. Existing verified downloads are reused. Importing external GGUF files still works without copying them.

## Optional offline AI

With a trusted GGUF file, select Models → Import GGUF. The bundled CPU llama.cpp worker starts when a question needs it. It listens on loopback with a temporary credential. It unloads after 10 minutes idle by default. For local Ollama instead, disable cloud features on your Ollama server and use Check Ollama. JARVIS filters known remote entries. Only connect to a trusted local installation.

To fetch the selected [Qwen3 4B Q4_K_M](https://huggingface.co/Qwen/Qwen3-4B-GGUF) and [Whisper Small](https://huggingface.co/ggerganov/whisper.cpp) files, run the following from the project folder in PowerShell. The script uses HTTPS and verifies pinned SHA-256 values. Both downloads together use about 3 GB. Choose -Model Chat or -Model Voice for just one.

    .\models.ps1 -Model Both

In Models, import the GGUF and select the Whisper .bin from %LOCALAPPDATA%\JarvisMini\models. Hold the mic for up to 30 seconds, release and review the transcript before sending. A compatible 16 kHz mono microphone and Windows mic permission are needed. Read replies aloud is optional and uses installed system voices.

Built-in commands are parsed locally. Model output is plain text and cannot invoke tools. General chat uses a short in-memory history. Speech uses temporary audio and transcript files during transcription. Settings, chosen paths, reminders and daily active time are stored in an unencrypted SQLite database in %LOCALAPPDATA%\JarvisMini. Keep private content out of reminder titles. Only choose trusted model files.

## Develop and test

Windows 11 x64, uv, PowerShell and Windows curl are required. Use the project root.

    uv sync --locked
    .\runtime.ps1
    uv run run.py

runtime.ps1 fetches pinned Windows CPU binaries for llama.cpp and whisper.cpp, verifies the archives and extracts them under runtime. It does not fetch model weights. It is optional for Essentials mode.

    uv format --check
    uv run ruff check .
    uv check
    uv run ty check
    uv run pytest
    uv audit
    .\build.ps1

The direct ty command is the locked fallback for older uv versions that warn about project metadata. The build regenerates dist/JarvisMini and performs an offscreen startup test with a temporary database. Optional JARVIS_PREVIEW=1 during pytest saves dashboard images to an existing build directory.

## Preview limits

- Additional accessories, onboarding, startup integration, installer and code signing are pending.
- Activity is estimated from Windows input idle time. Reading may look idle. Time stops accruing after 60 seconds of inactivity. Five minutes away resets the stretch and eye timers. Wellness intervals restart when the app restarts. Custom reminders persist. Reminders run only while the companion is running.
- Filename search is on demand. Full indexing, advanced filters, recurring custom schedules and rich progress views are pending.
- Verify actual inference speed, speech quality, idle resources, DPI, multi-monitor behavior and keyboard shortcuts on the target machine. The automated tests use synthetic files, simulated model responses and an offscreen desktop.
- Before external redistribution, review third-party license and source obligations, asset rights and packaging. This build is for local development.
