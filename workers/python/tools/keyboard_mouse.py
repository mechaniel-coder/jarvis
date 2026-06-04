"""
Keyboard and Mouse Automation Tools
"""
import pyautogui
from typing import Dict, Any
import time


# Safety settings
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1


def type_text(text: str, interval: float = 0.05) -> Dict[str, Any]:
    """
    Type text using keyboard automation
    
    Args:
        text: Text to type
        interval: Interval between keystrokes (seconds)
        
    Returns:
        Result dictionary
    """
    try:
        pyautogui.typewrite(text, interval=interval)
        
        return {
            'status': 'success',
            'message': f'Typed {len(text)} characters',
            'text': text,
            'length': len(text)
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error typing text: {str(e)}'
        }


def press_key(key: str, modifiers: list = None) -> Dict[str, Any]:
    """
    Press a keyboard key or combination
    
    Args:
        key: Key name (e.g., 'enter', 'a', 'f1')
        modifiers: List of modifier keys ['ctrl', 'shift', 'alt']
        
    Returns:
        Result dictionary
    """
    try:
        if modifiers:
            # Press combination (e.g., Ctrl+C)
            pyautogui.hotkey(*modifiers, key)
            key_combo = '+'.join(modifiers + [key])
            message = f'Pressed {key_combo}'
        else:
            # Press single key
            pyautogui.press(key)
            message = f'Pressed {key}'
            
        return {
            'status': 'success',
            'message': message,
            'key': key,
            'modifiers': modifiers or []
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error pressing key: {str(e)}'
        }


def click_mouse(x: int, y: int, button: str = 'left', clicks: int = 1) -> Dict[str, Any]:
    """
    Click mouse at coordinates
    
    Args:
        x: X coordinate
        y: Y coordinate
        button: Mouse button ('left', 'right', 'middle')
        clicks: Number of clicks (1 for single, 2 for double)
        
    Returns:
        Result dictionary
    """
    try:
        pyautogui.click(x, y, clicks=clicks, button=button)
        
        click_type = 'Double-clicked' if clicks == 2 else 'Clicked'
        
        return {
            'status': 'success',
            'message': f'{click_type} {button} button at ({x}, {y})',
            'x': x,
            'y': y,
            'button': button,
            'clicks': clicks
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error clicking mouse: {str(e)}'
        }


def move_mouse(x: int, y: int, duration: float = 0.5) -> Dict[str, Any]:
    """
    Move mouse to coordinates
    
    Args:
        x: X coordinate
        y: Y coordinate
        duration: Movement duration in seconds
        
    Returns:
        Result dictionary
    """
    try:
        pyautogui.moveTo(x, y, duration=duration)
        
        return {
            'status': 'success',
            'message': f'Moved mouse to ({x}, {y})',
            'x': x,
            'y': y
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Error moving mouse: {str(e)}'
        }


if __name__ == "__main__":
    # Test
    print("Testing keyboard/mouse automation...")
    print("Move mouse to top-left corner to activate failsafe")
    
    time.sleep(2)
    print("\nTyping text...")
    result = type_text("Hello from Jarvis!")
    print(result)
