# Editor screenshots for a how-to guide, on a hidden X screen

Verified on Linux (Arch, Hyprland desktop left untouched), Unity 7000.0.0a21, Entities 7.0.0. This extends the Xvfb lines in `SKILL.md` section 1.

## Getting Xvfb without root

- No `Xvfb` and no sudo: `pacman -Sp xorg-server-xvfb` prints the mirror URL. Download it and compare `sha256sum` with the `%SHA256SUM%` line from `tar -xOf /var/lib/pacman/sync/extra.db --wildcards 'xorg-server-xvfb-*/desc'`. Then extract only `usr/` into a scratch folder and run `usr/bin/Xvfb` from there. Its dependencies (`xorg-server-common`, `libxfont2`, `pixman` and others) were already installed alongside Xwayland.

## Launching and stopping

- `setsid nohup <Editor>/Unity ... & echo $!` prints the launcher's PID, not the Editor's. Get the Editor's PID with `pgrep -f "projectPath <absolute path>"` before you wait on it or kill it.
- Quitting with `EditorApplication.ExecuteMenuItem("File/Exit")` from inside an `EditorApplication.update` callback ended in a modal dialog: "GetManagerFromContext: pointer to object of manager 'TimeManager' is NULL", with a Quit button. The log shows `Assertion failed on expression: '!gAlreadyClosing'`. After you click Quit, `UnityBugReporter --origin EditorCrash` starts. Kill its PID so it does not send a report.

## Driving the Editor

- A file-polled harness is enough. Put it in an embedded package (`Packages/<name>/`, Editor-only asmdef, `[InitializeOnLoad]`, only active when an environment variable is set). For each `cmd-N` file it writes an `ok-N` reply. Useful verbs: open a scene, `ExecuteMenuItem`, select or ping an asset, set `EditorWindow.position`, and list `Resources.FindObjectsOfTypeAll<EditorWindow>()` with each window's `position`, `docked` and focus. The embedded package adds an entry to `Packages/packages-lock.json`, so restore that file after you delete the package.
- Unity 7 analyzers flag the helper too, and the warning sits in the status bar of every capture. `AppDomain.GetAssemblies()` gives UAC0005; use `TypeCache.GetTypesDerivedFrom<EditorWindow>()`. Static fields without `AutoStaticsCleanup` or `NoAutoStaticsCleanup` give UAL0010/UAL0013. Clear the Console before capturing: call `UnityEditor.LogEntries.Clear` by reflection.
- The default 7000 layout already has a Timeline tab next to Project and Console. Selecting a `TimelineAsset` in the Project window shows it in the Timeline window without a director. With the pointer over the tracks, `xdotool key a` frames all. Each `xdotool click 5` zooms out one small step; going from a 15-frame view to a 90-frame view took about 25 steps.
- Right-click menus, the Timeline **+** menu with its submenus, and main-menu dropdowns all open as real X windows that `import -window root` captures. Move the pointer over a submenu row to open it, and press `Escape` to close.
- With no window manager, `EditorWindow.GetWindow<T>(params Type[] desiredDockNextTo)` (generic, through reflection) left the Test Runner floating where it was last placed. Setting its `position` resized it. After Play mode the main window covers floating windows, so bring them back with `xdotool windowraise <id>`.
- Clicking an **Edit** button or a script in the hidden Editor would open the person's code editor on their desktop. Add `[OnOpenAsset(-1000)] static bool Caught(EntityId asset, int line)` to the helper, log `AssetDatabase.GetAssetPath(asset)` and `line`, and return `true`: nothing opens, and the log shows which file and line the button asked for (7000.0.0b2).
- Double-click a dock tab (for example Game) to maximize it, and again to restore it. In Play mode the Hierarchy shows `Default World > <SubScene> > Entity(i:v)`. Click an entity to see its components in the Inspector, including nested struct fields behind a foldout.

## Making the pictures

- Crop each capture to the panel that matters before you draw on it. A full 1920x1080 capture shown at page width makes Editor text unreadable.
- ImageMagick is enough. Draw boxes with `-draw "roundrectangle ..."`. Make labels with `label:` plus `-border`, then `-composite` them at a computed `-geometry`.

## Recipe moved from SKILL.md (Linux, Xvfb)

- **Real Editor screenshots on Linux without touching the person's desktop (verified 7000.0.0a20, Mesa OpenGL 4.5 in Xvfb):**
  - Run `Xvfb :99 -screen 0 1920x1080x24 -nolisten tcp &`, then `env -u WAYLAND_DISPLAY DISPLAY=:99 XDG_SESSION_TYPE=x11 <Editor>/Unity -projectPath <scratch> -logFile <log> -yourFlag`. An `[InitializeOnLoad]` harness reads the flag and does the steps.
  - Before the GUI run, fix these in batch through Unity:
    - Active Input Handling 0 shows an "Enable and Restart" dialog. Set `new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings")).FindProperty("activeInputHandler").intValue = 1`.
    - A project with no render pipeline shows "Your project has no render pipeline" instead of the Game view. Create `UniversalRenderPipelineAsset.Create(ScriptableObject.CreateInstance<UniversalRendererData>())` (both as assets), then set `GraphicsSettings.defaultRenderPipeline` and `QualitySettings.renderPipeline` for each quality level.
  - With no window manager, `EditorGUIUtility.SetMainWindowPosition` does not resize the main window: it stayed 941 px wide at x 960. `xdotool search --onlyvisible --name '.*'` lists the windows; `xdotool windowmove <id> 0 0 windowsize <id> 1920 1080` resizes it.
  - The Editor restores floating windows from the last session. A UI Builder whose UXML was deleted showed a runtime panel instead, so close stale `Builder` windows when the harness starts.
  - Capture with `import -window root -display :99 out.png`. Drive the Editor with real input: `xdotool mousemove X Y click 1`, `key a` (Timeline: frame all), `click 5` (scroll). `GenericMenu` dropdowns open as real popups you can capture.
  - Let the harness pause at marker files (wait until `go-<step>` exists) so you can look, click and capture between steps. Watch the log for each pause and for silence.
  - Do not run `pkill -f 'Xvfb :99'` from a tool shell: its own command line contains the pattern, so it kills itself. Kill by PID, or anchor the pattern with `^`.
  - Guide screenshots (Xvfb without root, a file-polled harness, Timeline zoom, menus, floating windows, the crash dialog on `File/Exit`): `references/editor-screenshots-xvfb.md`.

## Entities, logs and quitting under Xvfb (verified 7000.0.0a22, 2026-12-03, IAFahim/studio)

- **Xvfb's Mesa software OpenGL drew no Entities Graphics entities in Play mode.** In edit mode the closed SubScene's Leader capsule drew in both the Scene and the Game view. In Play mode the same scene drew the ground, the UI Toolkit panel and Gi's Scene-view overlay, but none of the 600 baked capsules. bond's own Influence playground did the same. Their data was fine (finite `LocalTransform`, `EntitiesGraphicsChunkInfo` present), and a batch run on the RTX 3060 (no `-nographics`) drew all of them. Never judge entity rendering from an Xvfb capture. Render `Camera.main` into a `RenderTexture` in a graphics batch PlayMode test and count pixels of the colours you expect (studio `TheCameraSeesTheLeaderAndTheCrowd`, which also saves the frame as a PNG).
- A windowed Editor launched without `-logFile` writes `~/.config/unity3d/Editor.log`, but that log stopped after the startup lines for minutes while the Editor compiled and ran. Watch the screen (`import -window root`), not that log, or pass `-logFile`.
- With no window manager, `xdotool key ctrl+q` reached nothing, because no window had keyboard focus. Clicking **File > Exit** with `xdotool mousemove ... click 1` quit cleanly in 10 to 20 s. Never SIGTERM a windowed Editor.
- `xdotool search --onlyvisible --name 'Studio Window'` found nothing for 180 s while the Editor still compiled, then the window appeared. Wait for the window you need, not only for the main window.
- `xdotool windowmove <id> 0 0 windowsize <id> 1920 1080` on the main window, then double-clicking a dock tab (Game), gives a full-screen Game view for a capture.

## Check the renderer and the saved frame

- A graphics-enabled Linux batch run logged `Forcing GfxDevice: Vulkan`, then `Vulkan detection: 0`, followed by `Renderer: llvmpipe` and `Creating OpenGL 4.5 graphics device`. All six selected graphics tests passed, including two that read changing skin matrices. Report the backend Unity actually selected. When a job requires Vulkan, check `SystemInfo.graphicsDeviceType == GraphicsDeviceType.Vulkan` and record the device name.
- Open each saved frame. One crowd frame showed almost no dancers while the test counted 10,000 playing entities. The next frame showed the dense 100,000-dancer wave. A separate UI Toolkit frame had the panels and buttons in place with many letters missing. For automated checks, test the expected image region as well as the underlying ECS state.
- When UI Toolkit labels in a batch camera capture had missing or misplaced letters, warming the render targets for 25 frames and changing the scene order still left gaps. A Linux Xvfb run with `-batchmode -force-glcore -job-worker-count 1` on llvmpipe produced readable text on all three affected panels. The run changed two flags together. It does not isolate the cause. Use this combination for screenshot troubleshooting only and keep the normal worker count for job and performance tests.
- A saved `PanelSettings` lost its `themeStyleSheet` when a sample was replaced. Restore a valid theme through the Editor and inspect the pixels. In a separate Linux Vulkan capture check on the same RTX 3060, the same panel showed stretched letters with `-job-worker-count 4` and readable text with `-job-worker-count 1`. Both screenshot tests passed. Use one worker only for the capture retry.
