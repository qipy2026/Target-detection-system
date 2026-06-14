import os
import uuid
from pathlib import Path

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp'}
ALLOWED_VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv'}
MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10MB
MAX_VIDEO_SIZE = 500 * 1024 * 1024  # 500MB


def get_file_extension(filename):
    """Get the file extension in lowercase."""
    _, ext = os.path.splitext(filename)
    return ext.lower()


def is_allowed_image(filename):
    """Check if the file is an allowed image type."""
    return get_file_extension(filename) in ALLOWED_IMAGE_EXTENSIONS


def is_allowed_video(filename):
    """Check if the file is an allowed video type."""
    return get_file_extension(filename) in ALLOWED_VIDEO_EXTENSIONS


def validate_file_size(size, max_size):
    """Validate file size."""
    return size <= max_size


def generate_unique_filename(original_filename, prefix=''):
    """Generate a unique filename while preserving extension."""
    ext = get_file_extension(original_filename)
    unique_name = f"{prefix}{uuid.uuid4()}{ext}" if prefix else f"{uuid.uuid4()}{ext}"
    return unique_name


def ensure_dir(path):
    """Ensure a directory exists."""
    Path(path).mkdir(parents=True, exist_ok=True)
    return path
