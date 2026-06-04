"""
Jarvis Intent Parser
Converts natural language into structured action plans using LLM
"""
import os
import json
from typing import List, Dict, Any
from openai import OpenAI
from anthropic import Anthropic


class IntentParser:
    """Parses natural language commands into structured plans"""
    
    def __init__(self, provider: str = "openai", model: str = "gpt-4-turbo-preview"):
        self.provider = provider
        self.model = model
        
        if provider == "openai":
            self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        elif provider == "anthropic":
            self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        else:
            raise ValueError(f"Unknown provider: {provider}")
            
    def parse(self, user_input: str, context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Parse natural language into structured action plan
        
        Returns list of semantic actions like:
        [
            {"action": "clone_repo", "target": "github", "repo": "owner/repo"},
            {"action": "install_dependencies", "target": "local"},
            ...
        ]
        """
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(user_input, context)
        
        if self.provider == "openai":
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                response_format={"type": "json_object"}
            )
            result = json.loads(response.choices[0].message.content)
            
        elif self.provider == "anthropic":
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=2000,
                messages=[
                    {"role": "user", "content": f"{system_prompt}\n\n{user_prompt}"}
                ]
            )
            result = json.loads(response.content[0].text)
            
        return result.get('actions', [])
        
    def _build_system_prompt(self) -> str:
        """Build the system prompt for LLM"""
        return """You are Jarvis, an AI automation assistant. Your role is to parse natural language commands into structured action plans.

You have access to these types of actions:

**System Actions (Python)**:
- open_app: Open an application
- close_app: Close an application
- run_command: Execute shell command
- read_file: Read file contents
- write_file: Write to file
- delete_file: Delete file
- list_files: List directory contents
- move_file: Move/rename file
- type_text: Type text via keyboard
- press_key: Press keyboard keys
- click_mouse: Click at coordinates

**App Actions (Node)**:
- discord_send_message: Send Discord message
- chrome_open: Open URL in Chrome
- chrome_scrape: Scrape webpage content
- github_clone: Clone repository
- github_create_repo: Create GitHub repo

**Remote Actions**:
- ssh_run: Execute remote command
- docker_restart: Restart container
- ec2_start: Start EC2 instance

Parse the user's command into a sequence of actions. Return JSON:
{
  "actions": [
    {
      "action": "action_name",
      "target": "python|node|remote",
      "args": {...},
      "description": "Human readable description"
    }
  ]
}

Be specific with arguments. For file operations, use absolute paths. For apps, use common names (notepad, chrome, vscode).
"""
    
    def _build_user_prompt(self, user_input: str, context: Dict[str, Any] = None) -> str:
        """Build the user prompt with context"""
        prompt = f"Parse this command into actions: {user_input}"
        
        if context:
            prompt += f"\n\nContext: {json.dumps(context)}"
            
        return prompt


class SimpleIntentParser:
    """Fallback parser without LLM (pattern matching)"""
    
    def parse(self, user_input: str) -> List[Dict[str, Any]]:
        """Simple pattern-based parsing"""
        actions = []
        text = user_input.lower()
        
        # Open app patterns
        if "open" in text:
            if "notepad" in text:
                actions.append({
                    "action": "open_app",
                    "target": "python",
                    "args": {"name": "notepad"},
                    "description": "Open Notepad"
                })
            elif "chrome" in text or "browser" in text:
                actions.append({
                    "action": "open_app",
                    "target": "python",
                    "args": {"name": "chrome"},
                    "description": "Open Chrome"
                })
            elif "vscode" in text or "vs code" in text or "code" in text:
                actions.append({
                    "action": "open_app",
                    "target": "python",
                    "args": {"name": "code"},
                    "description": "Open VS Code"
                })
                
        # File operations
        if "list files" in text or "show files" in text:
            # Extract path or use default
            import re
            path_match = re.search(r'in\s+([A-Za-z]:\\[^\s]+)', text)
            path = path_match.group(1) if path_match else "C:\\Users"
            
            actions.append({
                "action": "list_files",
                "target": "python",
                "args": {"path": path},
                "description": f"List files in {path}"
            })
            
        # Clean downloads
        if "clean" in text and "download" in text:
            actions.extend([
                {
                    "action": "list_files",
                    "target": "python",
                    "args": {"path": "C:\\Users\\Downloads"},
                    "description": "List downloads"
                },
                {
                    "action": "move_file",
                    "target": "python",
                    "args": {"source": "C:\\Users\\Downloads\\*old*", "destination": "C:\\Archive"},
                    "description": "Archive old files"
                }
            ])
            
        return actions


if __name__ == "__main__":
    # Test with simple parser
    parser = SimpleIntentParser()
    result = parser.parse("Open notepad")
    print("Actions:", json.dumps(result, indent=2))
    
    result = parser.parse("Clean my downloads folder")
    print("\nActions:", json.dumps(result, indent=2))
