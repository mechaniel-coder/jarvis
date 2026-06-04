"""
Command Execution Tool
Execute shell commands with safety checks
"""
import subprocess
from typing import Dict, Any, List


def run_command(command: str, shell: str = "powershell", timeout: int = 30) -> Dict[str, Any]:
    """
    Execute a shell command
    
    Args:
        command: Command to execute
        shell: Shell to use ('powershell', 'cmd')
        timeout: Maximum execution time in seconds
        
    Returns:
        Result dictionary with stdout, stderr, returncode
    """
    # Safety check - block dangerous commands
    dangerous_patterns = [
        'rm -rf /',
        'del /f /s /q C:\\',
        'format',
        'rmdir /s /q C:\\',
        'rd /s /q C:\\'
    ]
    
    for pattern in dangerous_patterns:
        if pattern.lower() in command.lower():
            return {
                'status': 'blocked',
                'message': f'Command blocked for safety: contains "{pattern}"',
                'stdout': '',
                'stderr': '',
                'returncode': -1
            }
    
    try:
        if shell == "powershell":
            cmd = ['powershell', '-Command', command]
        elif shell == "cmd":
            cmd = ['cmd', '/c', command]
        else:
            return {
                'status': 'error',
                'message': f'Unknown shell: {shell}',
                'stdout': '',
                'stderr': '',
                'returncode': -1
            }
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        return {
            'status': 'success',
            'message': 'Command executed',
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode,
            'command': command
        }
        
    except subprocess.TimeoutExpired:
        return {
            'status': 'timeout',
            'message': f'Command timed out after {timeout} seconds',
            'stdout': '',
            'stderr': '',
            'returncode': -1
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error executing command: {str(e)}',
            'stdout': '',
            'stderr': '',
            'returncode': -1
        }


if __name__ == "__main__":
    # Test
    print("Testing command execution...")
    
    result = run_command("Get-Date")
    print("Result:", result)
    
    result = run_command("dir", shell="cmd")
    print("\nDir result:", result['stdout'][:200])
