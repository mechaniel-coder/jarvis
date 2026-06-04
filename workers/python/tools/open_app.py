"""
Application Control Tools
Open and close applications on Windows
"""
import subprocess
import os
import psutil
from typing import Dict, Any


def open_app(name: str) -> Dict[str, Any]:
    """
    Open an application by name
    
    Args:
        name: Application name (e.g., 'notepad', 'chrome', 'code')
        
    Returns:
        Result dictionary with status
    """
    # Common application paths
    app_paths = {
        'notepad': 'notepad.exe',
        'calc': 'calc.exe',
        'calculator': 'calc.exe',
        'explorer': 'explorer.exe',
        'cmd': 'cmd.exe',
        'powershell': 'powershell.exe',
        'chrome': r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        'firefox': r'C:\Program Files\Mozilla Firefox\firefox.exe',
        'edge': r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        'vscode': r'C:\Program Files\Microsoft VS Code\Code.exe',
        'code': r'C:\Program Files\Microsoft VS Code\Code.exe',
        'outlook': r'C:\Program Files\Microsoft Office\root\Office16\OUTLOOK.EXE',
        'excel': r'C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE',
        'word': r'C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE'
    }
    
    app_name = name.lower()
    
    try:
        if app_name in app_paths:
            # Try direct path
            app_path = app_paths[app_name]
            if os.path.exists(app_path):
                subprocess.Popen([app_path])
                return {
                    'status': 'success',
                    'message': f'Opened {name}',
                    'method': 'direct_path'
                }
        
        # Try as executable name
        subprocess.Popen([name])
        return {
            'status': 'success',
            'message': f'Opened {name}',
            'method': 'executable'
        }
        
    except FileNotFoundError:
        # Try via Start menu search
        try:
            subprocess.Popen(['cmd', '/c', 'start', '', name])
            return {
                'status': 'success',
                'message': f'Opened {name} via Start menu',
                'method': 'start_menu'
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': f'Could not open {name}: {str(e)}'
            }
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error opening {name}: {str(e)}'
        }


def close_app(name: str) -> Dict[str, Any]:
    """
    Close an application by name
    
    Args:
        name: Application name or process name
        
    Returns:
        Result dictionary with status
    """
    app_name = name.lower()
    closed_count = 0
    
    # Common process names
    process_map = {
        'notepad': 'notepad.exe',
        'chrome': 'chrome.exe',
        'firefox': 'firefox.exe',
        'edge': 'msedge.exe',
        'vscode': 'Code.exe',
        'code': 'Code.exe',
        'outlook': 'OUTLOOK.EXE',
        'excel': 'EXCEL.EXE',
        'word': 'WINWORD.EXE'
    }
    
    process_name = process_map.get(app_name, f'{app_name}.exe')
    
    try:
        # Find and terminate processes
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] and proc.info['name'].lower() == process_name.lower():
                proc.terminate()
                closed_count += 1
                
        if closed_count > 0:
            return {
                'status': 'success',
                'message': f'Closed {closed_count} instance(s) of {name}',
                'count': closed_count
            }
        else:
            return {
                'status': 'not_found',
                'message': f'{name} is not running',
                'count': 0
            }
            
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error closing {name}: {str(e)}'
        }


if __name__ == "__main__":
    # Test
    print("Opening notepad...")
    result = open_app("notepad")
    print(result)
    
    import time
    time.sleep(2)
    
    print("\nClosing notepad...")
    result = close_app("notepad")
    print(result)
