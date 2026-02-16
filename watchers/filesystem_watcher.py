"""
=============================================================
  FILE SYSTEM WATCHER — Bronze Tier
  AI Employee Project
=============================================================

  Install:  pip install watchdog
  Run:      python watchers/filesystem_watcher.py
  Test:     Drop any file in the /Inbox folder

  What it does:
    - Monitors /Inbox for new files (checks every 5 seconds)
    - Copies new files to /Needs_Action with FILE_ prefix
    - Creates a .md metadata file with YAML frontmatter
    - Logs all activity to console and /Logs/watcher.log

  Stop:     Press Ctrl+C

=============================================================
"""

import os
import sys
import time
import shutil
import logging
from datetime import datetime

try:
    from watchdog.observers import Observer
    from watchdog.observers.polling import PollingObserver
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("=" * 55)
    print("  ERROR: watchdog library not installed")
    print("  Run:   pip install watchdog")
    print("=" * 55)
    sys.exit(1)


# ── Paths ───────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INBOX_DIR = os.path.join(BASE_DIR, "Inbox")
NEEDS_ACTION_DIR = os.path.join(BASE_DIR, "Needs_Action")
LOGS_DIR = os.path.join(BASE_DIR, "Logs")

CHECK_INTERVAL = 5  # seconds


# ── Logger Setup ────────────────────────────────────────────
def setup_logger():
    """Configure logging to both console and file."""
    os.makedirs(LOGS_DIR, exist_ok=True)
    log_path = os.path.join(LOGS_DIR, "watcher.log")

    logger = logging.getLogger("FileWatcher")
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setFormatter(formatter)
    logger.addHandler(console)

    # File handler
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


logger = setup_logger()


# ── Metadata Generator ─────────────────────────────────────
def create_metadata_file(original_name, file_size, dest_filename):
    """
    Create a .md metadata file in /Needs_Action with YAML frontmatter.

    Format:
      ---
      type: file_drop
      original_name: [filename]
      size: [bytes]
      status: pending
      ---
    """
    name_without_ext = os.path.splitext(dest_filename)[0]
    meta_filename = f"{name_without_ext}_meta.md"
    meta_path = os.path.join(NEEDS_ACTION_DIR, meta_filename)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    content = f"""---
type: file_drop
original_name: {original_name}
size: {file_size}
status: pending
received_at: {timestamp}
---

# File Drop: {original_name}

- **Original Name:** {original_name}
- **Size:** {file_size:,} bytes
- **Status:** Pending
- **Received:** {timestamp}
- **Copied As:** {dest_filename}
"""

    try:
        with open(meta_path, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"Metadata created: {meta_filename}")
        return meta_path
    except Exception as e:
        logger.error(f"Failed to create metadata for {original_name}: {e}")
        return None


# ── File Processor ──────────────────────────────────────────
def process_new_file(filepath):
    """
    Process a single new file from /Inbox:
      1. Validate the file exists and is readable
      2. Copy to /Needs_Action with FILE_ prefix
      3. Create metadata .md file
    """
    filename = os.path.basename(filepath)

    # Skip temporary / partial files
    if filename.startswith(".") or filename.startswith("~"):
        logger.info(f"Skipping temp file: {filename}")
        return

    # Wait briefly for file write to complete
    time.sleep(0.5)

    # Validate file exists and is accessible
    if not os.path.exists(filepath):
        logger.warning(f"File vanished before processing: {filename}")
        return

    try:
        file_size = os.path.getsize(filepath)
    except OSError as e:
        logger.error(f"Cannot read file size for {filename}: {e}")
        return

    # Build destination path with FILE_ prefix
    dest_filename = f"FILE_{filename}"
    dest_path = os.path.join(NEEDS_ACTION_DIR, dest_filename)

    # Handle name collisions — append timestamp
    if os.path.exists(dest_path):
        name, ext = os.path.splitext(filename)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_filename = f"FILE_{name}_{stamp}{ext}"
        dest_path = os.path.join(NEEDS_ACTION_DIR, dest_filename)

    # Copy file to /Needs_Action
    try:
        os.makedirs(NEEDS_ACTION_DIR, exist_ok=True)
        shutil.copy2(filepath, dest_path)
        logger.info(f"Copied: {filename} --> {dest_filename}")
    except Exception as e:
        logger.error(f"Failed to copy {filename}: {e}")
        return

    # Create metadata file
    create_metadata_file(filename, file_size, dest_filename)

    logger.info(f"Processing complete for: {filename}")


# ── Watchdog Event Handler ──────────────────────────────────
class InboxHandler(FileSystemEventHandler):
    """Handles file system events in the /Inbox folder."""

    def on_created(self, event):
        """Triggered when a new file is created in /Inbox."""
        # Ignore directory creation events
        if event.is_directory:
            return

        filepath = event.src_path
        filename = os.path.basename(filepath)

        logger.info(f"New file detected in Inbox: {filename}")

        try:
            process_new_file(filepath)
        except Exception as e:
            logger.error(f"Error processing {filename}: {e}")
            logger.info("Skipping bad file, continuing watch...")

    def on_modified(self, event):
        """Log modifications (informational only)."""
        if not event.is_directory:
            filename = os.path.basename(event.src_path)
            logger.info(f"File modified in Inbox: {filename}")


# ── Main Entry Point ───────────────────────────────────────
def main():
    """Start the file system watcher on /Inbox."""

    # Ensure directories exist
    os.makedirs(INBOX_DIR, exist_ok=True)
    os.makedirs(NEEDS_ACTION_DIR, exist_ok=True)

    print()
    print("=" * 55)
    print("  FILE SYSTEM WATCHER — Bronze Tier")
    print("=" * 55)
    print()
    print(f"  Watching:    {INBOX_DIR}")
    print(f"  Output:      {NEEDS_ACTION_DIR}")
    print(f"  Interval:    {CHECK_INTERVAL}s")
    print(f"  Log file:    {os.path.join(LOGS_DIR, 'watcher.log')}")
    print()
    print("  Drop any file into /Inbox to trigger processing.")
    print("  Press Ctrl+C to stop.")
    print()
    print("─" * 55)
    logger.info("Watcher started — monitoring /Inbox")

    # Use PollingObserver for reliable cross-platform support
    # (works on Windows, network drives, and all Linux setups)
    event_handler = InboxHandler()
    observer = PollingObserver(timeout=CHECK_INTERVAL)
    observer.schedule(event_handler, INBOX_DIR, recursive=False)

    try:
        observer.start()
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print()
        logger.info("Ctrl+C received — shutting down watcher")
        observer.stop()
    except Exception as e:
        logger.error(f"Watcher crashed: {e}")
        observer.stop()

    observer.join()

    print("─" * 55)
    logger.info("Watcher stopped cleanly.")
    print()


if __name__ == "__main__":
    main()
