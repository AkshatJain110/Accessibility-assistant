"""
Security Manager Module
Handles temporary file cleanup, filename sanitization, and privacy controls.
"""

import os
import time
import logging
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)

# Allowed file extensions
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "bmp", "tiff", "gif"}

# Maximum file size (10 MB)
MAX_FILE_SIZE = 10 * 1024 * 1024


def sanitize_filename(filename: str) -> str:
    """Return a safe version of the filename."""
    return secure_filename(filename)


def is_allowed_file(filename: str) -> bool:
    """Check if the file extension is allowed."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def get_file_extension(filename: str) -> str:
    """Get the lowercase file extension."""
    if "." in filename:
        return filename.rsplit(".", 1)[1].lower()
    return ""


def cleanup_temp_files(directory: str, max_age_seconds: int = 300) -> int:
    """
    Remove temporary files older than max_age_seconds from the given directory.
    Returns the number of files removed.
    """
    if not os.path.isdir(directory):
        return 0

    removed = 0
    now = time.time()

    for filename in os.listdir(directory):
        filepath = os.path.join(directory, filename)
        if os.path.isfile(filepath):
            file_age = now - os.path.getmtime(filepath)
            if file_age > max_age_seconds:
                try:
                    os.remove(filepath)
                    removed += 1
                    logger.info(f"Cleaned up: {filename}")
                except OSError as e:
                    logger.warning(f"Failed to remove {filename}: {e}")

    return removed


def cleanup_file(filepath: str) -> bool:
    """Remove a single file immediately. Returns True if successful."""
    try:
        if os.path.isfile(filepath):
            os.remove(filepath)
            return True
    except OSError as e:
        logger.warning(f"Failed to remove {filepath}: {e}")
    return False


def validate_file_size(file_stream) -> bool:
    """
    Check if a file stream is within the allowed size limit.
    Resets the stream position after checking.
    """
    file_stream.seek(0, os.SEEK_END)
    size = file_stream.tell()
    file_stream.seek(0)
    return size <= MAX_FILE_SIZE
