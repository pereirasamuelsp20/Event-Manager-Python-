"""
File Handler
============
JSON-based persistence layer. Handles reading and writing
data files with robust error handling for FileNotFoundError
and JSONDecodeError. Auto-creates the data/ directory.
"""

import json
import os
import logging

logger = logging.getLogger(__name__)


class FileHandler:
    """Read and write JSON data files with safe error handling."""

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self._ensure_data_dir()

    def _ensure_data_dir(self) -> None:
        """Create the data directory if it does not exist."""
        try:
            os.makedirs(self.data_dir, exist_ok=True)
        except OSError as e:
            logger.error(f"Could not create data directory: {e}")

    def _filepath(self, filename: str) -> str:
        """Return full path to a data file."""
        return os.path.join(self.data_dir, filename)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------
    def load(self, filename: str) -> list:
        """
        Load a list of records from a JSON file.
        Returns an empty list if the file is missing or corrupt.
        """
        path = self._filepath(filename)
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                logger.warning(f"{filename}: expected list, got {type(data).__name__}")
                return []
        except FileNotFoundError:
            logger.info(f"{filename} not found — starting with empty data.")
            return []
        except json.JSONDecodeError as e:
            logger.error(f"{filename} is corrupt (JSONDecodeError): {e}")
            # Back up the corrupt file
            backup = path + ".bak"
            try:
                os.rename(path, backup)
                logger.info(f"Corrupt file backed up to {backup}")
            except OSError:
                pass
            return []
        except Exception as e:
            logger.error(f"Unexpected error loading {filename}: {e}")
            return []

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------
    def save(self, filename: str, data: list) -> bool:
        """
        Save a list of records to a JSON file.
        Returns True on success, False on failure.
        """
        path = self._filepath(filename)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except (OSError, TypeError) as e:
            logger.error(f"Failed to save {filename}: {e}")
            return False

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------
    def file_exists(self, filename: str) -> bool:
        """Check whether a data file exists."""
        return os.path.isfile(self._filepath(filename))

    def delete_file(self, filename: str) -> bool:
        """Delete a data file. Returns True on success."""
        path = self._filepath(filename)
        try:
            os.remove(path)
            return True
        except FileNotFoundError:
            return False
        except OSError as e:
            logger.error(f"Failed to delete {filename}: {e}")
            return False
