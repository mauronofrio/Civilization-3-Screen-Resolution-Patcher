# Civilization III: Conquests — Widescreen Resolution Patcher

Patches **Civilization III: Conquests** (Steam v1.22) to support any
widescreen resolution by keeping the height fixed at **768px** and
calculating the width needed to match your screen's aspect ratio.

```
Width = 768 × (screen_width / screen_height)
```

## Why 768px height?

768px is the game's original height. Keeping it fixed means:
- The HUD and UI stay at their original, readable size
- No scaling wrappers required (runs natively)
- The width automatically adapts to your screen's aspect ratio

## Requirements

- **Python 3.6+** — [python.org](https://www.python.org/downloads/)
- **Civilization III: Conquests** (Steam, v1.22)
- **NVIDIA GPU** with NVIDIA Control Panel (to add the custom resolution)

## Quick Start

### 1. Run the script

```bash
# Interactive mode (auto-detects Steam path)
python civ3_widescreen_patch.py

# Direct mode (auto-detects Steam path)
python civ3_widescreen_patch.py 5120 1440

# Custom executable path
python civ3_widescreen_patch.py -p "D:\Games\Civ3\Conquests\Civ3Conquests.exe"
python civ3_widescreen_patch.py -p "..." 5120 1440
```

The script calculates the required width and patches the executable.
A backup is created automatically as `Civ3Conquests.exe.backup_original`.

Skip step 2 if you're already using your monitor's native resolution
(some configurations don't need NVIDIA custom resolutions).

### 2. Add the custom resolution in NVIDIA Control Panel

**This step is REQUIRED.** DirectDraw can only use resolutions reported
as supported by the GPU driver.

1. Right-click on Desktop → **NVIDIA Control Panel**
2. **Display** → **Change resolution** → **Customize...**
3. **Create Custom Resolution**
4. Enter the width and height shown by the script
5. Timing: **Automatic**
6. Click **Test** then save

### 3. Launch the game

The game now starts in widescreen at the calculated resolution.

### Restore original

```bash
python civ3_widescreen_patch.py restore
python civ3_widescreen_patch.py -p "D:\Games\Civ3\..." restore   # with custom path
```

## Examples

| Monitor | Ratio | Internal resolution |
|---------|-------|--------------------|
| 1920×1080 | 16:9 | 1366×768 |
| 2560×1440 | 16:9 | 1366×768 |
| 3440×1440 | 21:9 | 1835×768 |
| 3840×1080 | 32:9 | 2730×768 |
| 5120×1440 | 32:9 | 2730×768 |

## Optional: High-quality scaling with cnc-ddraw

If you want to upscale the internal resolution to your monitor's native
resolution with better image quality:

1. Download `cnc-ddraw.zip` from [GitHub Releases](https://github.com/FunkyFr3sh/cnc-ddraw/releases/latest)
2. Extract **only** `ddraw.dll` into your `Conquests\` folder
3. Create `ddraw.ini` in the same folder:

```ini
[ddraw]
width=5120
height=1440
fullscreen=true
maintas=false
boxing=false
renderer=opengl
shader=Lanczos
nonexclusive=true
fixchilds=0
singlecpu=true
adjmouse=true

[Civ3Conquests]
width=5120
height=1440
fullscreen=true
maintas=false
boxing=false
renderer=opengl
shader=Lanczos
nonexclusive=true
fixchilds=0
singlecpu=true
adjmouse=true
```

Replace `5120` and `1440` with your monitor's native resolution.

**How it works:** the game renders at the internal resolution (e.g.
2730×768), cnc-ddraw intercepts DirectDraw and upscales to your native
resolution using the Lanczos shader. Since both have the same aspect
ratio, there are no black bars and no distortion.

To uninstall: simply delete `ddraw.dll` from the `Conquests\` folder.

## How the patch works

The script modifies 5 locations in the executable:

1. **DirectDraw surface** — changes 1024×768 to the new resolution
2. **Resolution selector** — forces the first tier to always match
3. **First tier values** — replaces 1600×1200 with the new resolution

The original resolution selector works like this:
```
if value ≥ 1600 → 1600×1200
else if ≥ 1280 → 1280×1024
else if ≥ 1152 → 1152×864
else           → 1024×768
```

The patch changes the first check to `if value ≥ 0` (always true), so the
game always picks the first tier — which we then change to the desired
resolution.

## Compatibility

| Version | Supported |
|---------|-----------|
| Steam v1.22 (Civ3Conquests.exe) | ✓ |
| Other versions | Not tested |

Supported executable MD5: `38e79a32832e17adbfe95112ad7c9e10`

## License

MIT
