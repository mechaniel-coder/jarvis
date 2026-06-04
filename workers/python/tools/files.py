"""
File Operations Tools
Read, write, delete, list, and move files
"""
from pathlib import Path
from typing import Dict, Any, List
import shutil
import glob
import os


def read_file(path: str, encoding: str = 'utf-8') -> Dict[str, Any]:
    """
    Read contents of a file
    
    Args:
        path: Absolute path to file
        encoding: File encoding (default: utf-8)
        
    Returns:
        Result dictionary with file contents
    """
    try:
        file_path = Path(path)
        
        if not file_path.exists():
            return {
                'status': 'not_found',
                'message': f'File not found: {path}',
                'content': None
            }
            
        if not file_path.is_file():
            return {
                'status': 'error',
                'message': f'Path is not a file: {path}',
                'content': None
            }
            
        content = file_path.read_text(encoding=encoding)
        
        return {
            'status': 'success',
            'message': f'Read {len(content)} characters from {file_path.name}',
            'content': content,
            'size': len(content),
            'path': str(file_path)
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error reading file: {str(e)}',
            'content': None
        }


def write_file(path: str, content: str, encoding: str = 'utf-8', 
               append: bool = False) -> Dict[str, Any]:
    """
    Write content to a file
    
    Args:
        path: Absolute path to file
        content: Content to write
        encoding: File encoding (default: utf-8)
        append: If True, append to file instead of overwriting
        
    Returns:
        Result dictionary
    """
    try:
        file_path = Path(path)
        
        # Create parent directories if needed
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        if append:
            with open(file_path, 'a', encoding=encoding) as f:
                f.write(content)
            action = 'Appended'
        else:
            file_path.write_text(content, encoding=encoding)
            action = 'Wrote'
            
        return {
            'status': 'success',
            'message': f'{action} {len(content)} characters to {file_path.name}',
            'path': str(file_path),
            'size': len(content)
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error writing file: {str(e)}'
        }


def delete_file(path: str) -> Dict[str, Any]:
    """
    Delete a file
    
    Args:
        path: Absolute path to file
        
    Returns:
        Result dictionary
    """
    try:
        file_path = Path(path)
        
        if not file_path.exists():
            return {
                'status': 'not_found',
                'message': f'File not found: {path}'
            }
            
        if file_path.is_dir():
            return {
                'status': 'error',
                'message': f'Path is a directory, not a file: {path}'
            }
            
        file_path.unlink()
        
        return {
            'status': 'success',
            'message': f'Deleted {file_path.name}',
            'path': str(file_path)
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error deleting file: {str(e)}'
        }


def list_files(path: str, pattern: str = "*", recursive: bool = False) -> Dict[str, Any]:
    """
    List files in a directory
    
    Args:
        path: Directory path
        pattern: Glob pattern (e.g., "*.txt")
        recursive: If True, search recursively
        
    Returns:
        Result dictionary with file list
    """
    try:
        dir_path = Path(path)
        
        if not dir_path.exists():
            return {
                'status': 'not_found',
                'message': f'Directory not found: {path}',
                'files': []
            }
            
        if not dir_path.is_dir():
            return {
                'status': 'error',
                'message': f'Path is not a directory: {path}',
                'files': []
            }
            
        if recursive:
            files = list(dir_path.rglob(pattern))
        else:
            files = list(dir_path.glob(pattern))
            
        file_list = [
            {
                'name': f.name,
                'path': str(f),
                'size': f.stat().st_size if f.is_file() else 0,
                'is_dir': f.is_dir(),
                'modified': f.stat().st_mtime
            }
            for f in files
        ]
        
        return {
            'status': 'success',
            'message': f'Found {len(file_list)} items in {dir_path.name}',
            'files': file_list,
            'count': len(file_list),
            'path': str(dir_path)
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error listing files: {str(e)}',
            'files': []
        }


def move_file(source: str, destination: str) -> Dict[str, Any]:
    """
    Move or rename a file
    
    Args:
        source: Source file path
        destination: Destination file path
        
    Returns:
        Result dictionary
    """
    try:
        src_path = Path(source)
        dst_path = Path(destination)
        
        if not src_path.exists():
            return {
                'status': 'not_found',
                'message': f'Source file not found: {source}'
            }
            
        # Create destination directory if needed
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.move(str(src_path), str(dst_path))
        
        return {
            'status': 'success',
            'message': f'Moved {src_path.name} to {dst_path}',
            'source': str(src_path),
            'destination': str(dst_path)
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error moving file: {str(e)}'
        }


if __name__ == "__main__":
    # Test
    print("Testing file operations...")
    
    # Write test
    result = write_file("C:\\temp\\test.txt", "Hello from Jarvis!")
    print("Write result:", result)
    
    # Read test
    result = read_file("C:\\temp\\test.txt")
    print("Read result:", result)
    
    # List test
    result = list_files("C:\\temp")
    print("List result:", result)
