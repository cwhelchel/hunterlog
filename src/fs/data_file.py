# thanks claude you dumb clanker

from datetime import datetime
import os
from pathlib import Path
from typing import Optional, List
import logging as L

from fs.glob import hl_data_dir

log = L.getLogger(__name__)


class DataFile:
    '''
    Abstracts Hunterlog data file objects with only a file name. The files are
    located in the data directory.

    Attributes:
        name (str): The name of the file
    '''

    def __init__(self, name: str, sub_dir: str = ""):
        '''
        Initialize a file system object.

        Args:
            name: Name of the file. Can have prepended partial path that will
            be created in data_root location
            sub_dir: a sub-directory within the HL data dir. Will be created
        '''
        self.name = name
        self.root = hl_data_dir
        self.sub_dir = sub_dir

        if not self.sub_dir_exists:
            Path(self.sub_directory).mkdir(exist_ok=True)

        if self.sub_dir_exists:
            self.root = self.sub_directory
            # dont want to get into some bugs so clear out sub dir value
            self.sub_dir = ""

    @property
    def full_path(self) -> str:
        '''Returns the complete path to the file system object.'''
        return os.path.join(self.root, self.name)

    @property
    def sub_directory(self) -> str:
        '''Returns the complete path to the file system object.'''
        return os.path.join(self.root, self.sub_dir)

    @property
    def exists(self) -> bool:
        '''Check if the file system object exists.'''
        return os.path.exists(self.full_path)

    @property
    def sub_dir_exists(self) -> str:
        '''Returns the complete path to the file system object.'''
        return os.path.exists(self.sub_directory)

    @property
    def is_file(self) -> bool:
        '''Check if the object is a file.'''
        return os.path.isfile(self.full_path)

    @property
    def is_directory(self) -> bool:
        '''Check if the object is a directory.'''
        return os.path.isdir(self.full_path)

    @property
    def size(self) -> Optional[int]:
        '''Get the size of the file in bytes (or None).'''
        if self.is_file:
            return os.path.getsize(self.full_path)
        return None

    @property
    def extension(self) -> str:
        '''Get the file extension (empty string if none).'''
        return os.path.splitext(self.name)[1]

    @property
    def modified_date(self) -> Optional[datetime]:
        '''Get the last file modification date'''
        if self.is_file and self.exists:
            return datetime.fromtimestamp(os.path.getmtime(self.full_path))
        return None

    def create(self, content: str = "") -> bool:
        '''
        Create the file with optional content.

        Args:
            content: Initial content for the file

        Returns:
            True if created successfully, False otherwise
        '''
        try:
            full_path = Path(self.full_path)
            temp_dirs = full_path.parent
            os.makedirs(temp_dirs, exist_ok=True)
            with open(self.full_path, 'w') as f:
                f.write(content)
            return True
        except Exception as e:
            log.error(f"Error creating file {self}", exc_info=e)
            return False

    def read(self, encoding: str = 'utf-8') -> Optional[str]:
        '''
        Read file contents.

        Returns:
            File contents as string, or None if not a file or error occurs
        '''
        if not self.is_file:
            return None
        try:
            with open(self.full_path, 'r', encoding=encoding) as f:
                return f.read()
        except Exception as e:
            log.error(f"Error reading file {self}", exc_info=e)
            return None

    def write(self, content: str, encoding: str = "utf-8") -> bool:
        '''
        Write content to the file.

        Args:
            content: Content to write

        Returns:
            True if successful, False otherwise
        '''
        try:
            with open(self.full_path, 'w', encoding=encoding) as f:
                f.write(content)
            return True
        except Exception as e:
            log.error(f"Error writing to file {self}", exc_info=e)
            return False

    def append(self, content: str, encoding: str = "utf-8") -> bool:
        '''
        Append content to the file.

        Args:
            content: Content to append

        Returns:
            True if successful, False otherwise
        '''
        try:
            with open(self.full_path, 'a', encoding=encoding) as f:
                f.write(content)
            return True
        except Exception as e:
            log.error(f"Error appending to file {self}", exc_info=e)
            return False

    def delete(self) -> bool:
        '''
        Delete the file or directory.

        Returns:
            True if deleted successfully, False otherwise
        '''
        try:
            if self.is_file:
                os.remove(self.full_path)
            elif self.is_directory:
                os.rmdir(self.full_path)
            return True
        except Exception as e:
            log.error(f"Error deleting file {self}", exc_info=e)
            return False

    def list_contents(self) -> Optional[List[str]]:
        '''
        List contents of directory.

        Returns:
            List of names in directory, or None if not a directory
        '''
        if not self.is_directory:
            return None
        try:
            return os.listdir(self.full_path)
        except Exception as e:
            log.error(f"Error listing directory {self}", exc_info=e)
            return None

    def __str__(self) -> str:
        '''String representation of the object.'''
        try:
            if self.is_file:
                type = "file"
            elif self.is_directory:
                type = "directory"
            else:
                type = "non-existent"
            return f"<datafile(name='{self.name}',fullpath='{self.full_path}', type={type})>"  # NOQA
        except Exception as e: 
            log.warning("Error getting str for file obj", exc_info=e)
            return "<datafile(UNKNOWN ERROR)>"

    def __repr__(self) -> str:
        '''Developer-friendly representation.'''
        return f"<datafile(name='{self.name}', fullpath='{self.full_path}')>"
