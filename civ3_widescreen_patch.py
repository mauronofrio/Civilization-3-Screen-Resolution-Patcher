"""
Civilization III: Conquests - Widescreen Resolution Patcher
Version: 1.0
Compatible with: Steam v1.22 (Civ3Conquests.exe, 3,518,464 bytes)

This script patches the game executable to support widescreen resolutions
by keeping the height fixed at 768px and calculating the required width
to match your screen's aspect ratio.

IMPORTANT: The calculated resolution MUST be added as a custom resolution
in your NVIDIA Control Panel BEFORE launching the game. Without this step,
DirectDraw won't find the resolution and the game will crash on startup.
"""

import argparse
import struct
import os
import shutil
import sys

# ── Constants ────────────────────────────────────────────────────────────────

# Default Steam installation path (auto-detected if the exe exists here)
DEFAULT_PATH = (
    r"C:\Program Files (x86)\Steam\steamapps\common"
    r"\Sid Meier's Civilization III Complete\Conquests\Civ3Conquests.exe"
)

# Fixed base height (do not change)
BASE_HEIGHT = 768

# ── Offsets for patching (Steam v1.22) ──────────────────────────────────────
# These were found through reverse engineering of the executable.
# Do NOT change unless you are using a different game version.

OFFSETS = {
    # Primary DirectDraw surface: mov [esp+0x14], width
    "surface_width":  0x00178700,
    # Primary DirectDraw surface: mov [esp+0x18], height
    "surface_height": 0x00178708,
    # Resolution selector: cmp ebp, 1600  ->  cmp ebp, 0 (always match first tier)
    "selector_cmp":   0x00178C1F,
    # Resolution selector - tier 1: width (1600 -> new)
    "tier1_width":    0x00178C2B,
    # Resolution selector - tier 1: height (1200 -> new)
    "tier1_height":   0x00178C33,
}

# ── Functions ────────────────────────────────────────────────────────────────

def calculate_width(screen_width, screen_height, base_height=BASE_HEIGHT):
    """
    Calculate the required width to match the screen's aspect ratio
    with a fixed height of 768px.

    Formula: width = base_height * (screen_width / screen_height)
    """
    ratio = screen_width / screen_height
    return round(base_height * ratio)


def backup_exe(path):
    """Create a backup of the executable if it doesn't already exist."""
    backup = path + ".backup_original"
    if not os.path.exists(backup):
        shutil.copy2(path, backup)
        print(f"\n  Backup created: {os.path.basename(backup)}")
    else:
        print(f"\n  Backup already exists: {os.path.basename(backup)}")
    return backup


def patch_exe(path, width, height):
    """Apply the patches to the executable. Returns True on success."""
    with open(path, 'rb') as f:
        data = bytearray(f.read())

    patches = [
        (OFFSETS["surface_width"],  struct.pack('<I', 1024), struct.pack('<I', width),
         f"Surface: width 1024 -> {width}"),
        (OFFSETS["surface_height"], struct.pack('<I', 768),  struct.pack('<I', height),
         f"Surface: height 768 -> {height}"),
        (OFFSETS["selector_cmp"],   b'\x81\xFD\x40\x06\x00\x00',
                                     b'\x81\xFD\x00\x00\x00\x00',
         "Selector: cmp ebp,1600 -> cmp ebp,0 (always pick first tier)"),
        (OFFSETS["tier1_width"],    struct.pack('<I', 1600), struct.pack('<I', width),
         f"Tier 1: width 1600 -> {width}"),
        (OFFSETS["tier1_height"],   struct.pack('<I', 1200), struct.pack('<I', height),
         f"Tier 1: height 1200 -> {height}"),
    ]

    ok = 0
    for offset, old, new, desc in patches:
        if bytes(data[offset:offset+len(old)]) == bytes(old):
            data[offset:offset+len(new)] = bytes(new)
            ok += 1
            print(f"  [OK] {desc}")
        else:
            actual = ' '.join(f'{b:02X}' for b in data[offset:offset+len(old)])
            print(f"  [ERR] {desc}")
            print(f"        Actual bytes: {actual}")
            print(f"        The executable might not be the correct version.")

    if ok == 5:
        with open(path, 'wb') as f:
            f.write(data)
        return True
    return False


def check_exe(path):
    """Verify the executable size matches the expected version."""
    expected_size = 3518464
    actual_size = os.path.getsize(path)
    if actual_size != expected_size:
        print(f"\n  [WARNING] File size: {actual_size} bytes (expected: {expected_size})")
        print("  The executable version might not be compatible. Proceed with caution.")
        return False
    return True


def restore_exe(path):
    """Restore the original executable from backup."""
    backup = path + ".backup_original"
    if os.path.exists(backup):
        shutil.copy2(backup, path)
        print(f"\n  Executable restored from backup.")
        return True
    else:
        print(f"\n  [ERR] Backup not found: {backup}")
        print("  Make sure Civ3Conquests.exe.backup_original exists in the same folder.")
        return False


def get_aspect_ratio_label(ratio):
    """Return a human-readable aspect ratio label."""
    if ratio < 1.3:
        return "4:3 (square) — native 1024x768 may already work, no patch needed"
    elif ratio < 1.6:
        return "16:10"
    elif ratio < 1.8:
        return "16:9"
    elif ratio < 2.5:
        return "21:9"
    else:
        return "32:9"


# ── CLI ──────────────────────────────────────────────────────────────────────

def build_parser():
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        description="Civilization III: Conquests - Widescreen Resolution Patcher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python civ3_widescreen_patch.py                           Interactive mode
  python civ3_widescreen_patch.py 3840 1080                 Direct patch
  python civ3_widescreen_patch.py -p "D:\\Games\\Civ3.exe"  Custom path
  python civ3_widescreen_patch.py -p "..." 5120 1440        Custom path + direct
  python civ3_widescreen_patch.py restore                   Restore original
  python civ3_widescreen_patch.py -p "..." restore          Restore with custom path
        """,
    )

    parser.add_argument(
        "-p", "--path",
        default=None,
        help="Path to Civ3Conquests.exe (default: Steam install location)",
    )

    parser.add_argument(
        "action",
        nargs="?",
        default=None,
        help="Screen width (with height), or 'restore' to undo the patch",
    )

    parser.add_argument(
        "height",
        nargs="?",
        default=None,
        help="Screen height (only when width is provided)",
    )

    return parser


def resolve_path(user_path):
    """Resolve the executable path from user input or defaults."""
    if user_path:
        if not os.path.exists(user_path):
            print(f"\n[ERR] Executable not found: {user_path}")
            sys.exit(1)
        return user_path

    if os.path.exists(DEFAULT_PATH):
        return DEFAULT_PATH

    print(f"\n[ERR] Default Steam path not found:")
    print(f"  {DEFAULT_PATH}")
    print(f"\nUse --path to specify the location of Civ3Conquests.exe")
    print(f"Example: python civ3_widescreen_patch.py --path \"D:\\Games\\Civ3\\Conquests\\Civ3Conquests.exe\"")
    sys.exit(1)


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = build_parser()
    args = parser.parse_args()

    print("=" * 70)
    print("  Civilization III: Conquests - Widescreen Resolution Patcher")
    print("=" * 70)

    # Resolve exe path
    exe_path = resolve_path(args.path)
    print(f"\n  Target: {exe_path}")
    check_exe(exe_path)

    # Handle restore command
    if args.action and args.action.lower() == "restore":
        restore_exe(exe_path)
        return

    # Get screen resolution
    if args.action and args.height:
        # Direct mode: width and height provided
        try:
            sw = int(args.action)
            sh = int(args.height)
        except ValueError:
            print("\n[ERR] Screen width and height must be integers.")
            print("Example: python civ3_widescreen_patch.py 5120 1440")
            sys.exit(1)
    elif args.action and not args.height:
        print("\n[ERR] Both screen width and height are required.")
        print("Example: python civ3_widescreen_patch.py 5120 1440")
        print("         python civ3_widescreen_patch.py restore")
        sys.exit(1)
    else:
        # Interactive mode
        print("\nEnter your monitor resolution:")
        try:
            sw = int(input("  Width (e.g. 5120): "))
            sh = int(input("  Height (e.g. 1440): "))
        except (ValueError, EOFError):
            print("\nInvalid value.")
            sys.exit(1)

    # Calculate internal resolution
    internal_width = calculate_width(sw, sh)
    internal_height = BASE_HEIGHT
    ratio = sw / sh

    print(f"\n  Monitor resolution:  {sw}x{sh} ({ratio:.2f}:1)")
    print(f"  Fixed base height:   {BASE_HEIGHT}px")
    print(f"  Calculated width:    {internal_width}px  (768 × {sw}/{sh} = {internal_width})")
    print(f"  Internal resolution: {internal_width}x{internal_height}")
    print(f"  Aspect ratio:        {get_aspect_ratio_label(ratio)}")

    # NVIDIA instructions
    print(f"""
  ┌─────────────────────────────────────────────────────────────┐
  │  BEFORE LAUNCHING THE GAME:                                 │
  │                                                             │
  │  Add {internal_width}x{internal_height} as a custom resolution              │
  │  in your NVIDIA Control Panel:                              │
  │                                                             │
  │  1. Desktop → right-click → NVIDIA Control Panel            │
  │  2. Display → Change resolution → Customize                 │
  │  3. Create Custom Resolution                                │
  │  4. Horizontal pixels: {internal_width}  Vertical lines: {internal_height}         │
  │  5. Timing: Automatic                                       │
  │  6. Test and save                                           │
  └─────────────────────────────────────────────────────────────┘
""")

    # Confirm
    try:
        ok = input("  Apply the patch? (y/N): ").strip().lower()
        if ok not in ('y', 'yes'):
            print("\nAborted.")
            return
    except EOFError:
        print("\nAborted.")
        return

    # Backup and patch
    backup_exe(exe_path)
    print()

    if patch_exe(exe_path, internal_width, internal_height):
        print(f"\n  ✓ Patch applied successfully!")
        print(f"  The game will launch at {internal_width}x{internal_height}.")
        print(f"\n  To restore: python civ3_widescreen_patch.py restore")
        if args.path:
            print(f"               python civ3_widescreen_patch.py --path \"{exe_path}\" restore")
    else:
        print(f"\n  ✗ Patch failed. Restoring backup...")
        restore_exe(exe_path)


if __name__ == "__main__":
    main()
