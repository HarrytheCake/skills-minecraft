# One game-window PNG (Windows, live capture unchecked)

1. Ask the user to confirm the exact top-level HWND and PID of their running game client from the current launch. Java ownership alone does not identify Minecraft. Stop if either ID is uncertain. Keep the game visible, restored and stable; hide private chat and overlays.
2. From the skill folder, replace the placeholders and preview. Use a new PNG in an existing private local directory outside the repository, not a mapped or synced folder.

   ```text
   python -I scripts/winshot.py --hwnd <id> --pid <id> --out <new.png>
   ```

   Match the printed IDs (HWND accepts decimal or `0x` hex; PID decimal). Preview checks syntax only, on any platform. It neither inspects windows nor writes files.
3. With permission, repeat with `--capture` on Windows. The helper checks the visible, non-minimized window and live `java.exe` or `javaw.exe` owner before and after `PrintWindow` (client area only). The worker times out after 10 seconds. Limits: 8192 per side and 16,777,216 pixels. Use a stable directory you control: the helper rejects remote or unknown drives and redirected parents before capture and again before writing, but cannot prevent concurrent directory changes. It closes a temporary sibling before renaming it without replacing existing files. After an interruption, check for private `.winshot-*.tmp` files.
4. Require exit 0 and have the user inspect the PNG manually for the intended game, expected state and private details before using or sharing it. OpenGL may return blank, partial or stale frames; only uniform RGB is automatically rejected as blank. If capture fails or content is uncertain, leave visual verification pending. Never substitute a desktop screenshot.
