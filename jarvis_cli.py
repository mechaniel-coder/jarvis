#!/usr/bin/env python3
"""
Jarvis CLI Mode - No RabbitMQ Required
AI-Powered assistant with real understanding using Claude/OpenAI
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime
import platform
from dotenv import load_dotenv

# Load environment
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# Setup logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='[%(asctime)s] [JARVIS] %(levelname)s: %(message)s'
)
logger = logging.getLogger('JARVIS')

class JarvisCLI:
    """Jarvis in CLI mode with AI understanding"""
    
    def __init__(self):
        self.running = True
        self.ai_mode = False
        self.ai_provider = None
        self.conversation_history = []
        
        # Try to initialize AI (priority: Claude > OpenAI > Ollama local)
        try:
            from anthropic import Anthropic
            self.client = Anthropic()
            self.ai_mode = True
            self.ai_provider = "claude"
            logger.info("✓ Claude AI initialized")
        except (ImportError, Exception) as e:
            try:
                import openai
                self.client = openai.OpenAI()
                self.ai_mode = True
                self.ai_provider = "openai"
                logger.info("✓ OpenAI API initialized")
            except (ImportError, Exception) as e2:
                try:
                    # Try Ollama local LLM (no API key needed!)
                    import requests
                    ollama_url = os.getenv('OLLAMA_URL', 'http://localhost:11434')
                    # Test if Ollama is running
                    response = requests.get(f"{ollama_url}/api/tags", timeout=2)
                    if response.ok:
                        self.client = ollama_url
                        self.ai_mode = True
                        self.ai_provider = "ollama"
                        logger.info("✓ Ollama local AI initialized")
                    else:
                        raise Exception("Ollama not responding")
                except Exception as e3:
                    logger.info("⚠ AI not available, using basic mode")
                    logger.info(f"  Tip: Install Ollama for free local AI (ollama.com)")
                    self.ai_mode = False
                    self.ai_provider = None
        
        logger.info("Jarvis CLI Mode initialized")
        logger.info("Good day, Sir. I am at your service.")
    
    def process_command(self, user_input: str) -> str:
        """Process a command with real AI understanding"""
        command = user_input.strip().lower()
        
        # Always-available system commands
        if command in ['help', '?', 'commands']:
            return """
Available commands:
  help, ?           - Show this help
  time              - Current time & date
  info              - System information
  system            - Detailed system stats
  clear             - Clear conversation
  ai on/off         - Toggle AI mode
  exit, quit        - Exit Jarvis
  
Or just type naturally - I'll understand!
            """.strip()
        
        if command in ['time', 'what time is it?', 'current time']:
            return f"The current time is {datetime.now().strftime('%H:%M:%S on %A, %B %d, %Y')}"
        
        if command in ['info', 'system info', 'information']:
            return f"""
System Information:
  OS: {platform.system()} {platform.release()}
  Python: {sys.version.split()[0]}
  Processor: {platform.processor()}
  Machine: {platform.machine()}
  Jarvis Mode: AI-Enabled CLI
            """.strip()
        
        if command in ['system', 'sys stats', 'detailed info']:
            try:
                import psutil
                return f"""
Detailed System Statistics:
  CPU Usage: {psutil.cpu_percent()}%
  Memory: {psutil.virtual_memory().percent}% used
  Disk: {psutil.disk_usage('/').percent}% used
  Process Count: {len(psutil.pids())}
  Python: {sys.version.split()[0]}
  OS: {platform.system()} {platform.release()}
                """.strip()
            except Exception as e:
                return f"Could not retrieve system stats: {e}"
        
        if command in ['clear', 'reset', 'new conversation']:
            self.conversation_history = []
            return "Conversation cleared. Starting fresh, Sir."
        
        if command.startswith('ai '):
            mode = command[3:].strip()
            if mode in ['on', 'enable', 'true', 'yes']:
                self.ai_mode = True
                return "AI mode enabled. I will now use full understanding."
            elif mode in ['off', 'disable', 'false', 'no']:
                self.ai_mode = False
                return "AI mode disabled. I will use basic command mode."
            else:
                return f"Unknown AI mode: {mode}. Use 'ai on' or 'ai off'"
        
        if command in ['exit', 'quit', 'bye', 'goodbye']:
            self.running = False
            return "Very good, Sir. I shall await your next command. Farewell."
        
        # Use AI if enabled and API key available
        if self.ai_mode and hasattr(self, 'client'):
            return self._process_with_ai(user_input)
        
        # Fallback: keyword-based responses
        return self._process_with_keywords(user_input)
    
    def _process_with_ai(self, user_input: str) -> str:
        """Process command using AI understanding"""
        try:
            # Add to conversation history
            self.conversation_history.append({
                "role": "user",
                "content": user_input
            })
            
            system_prompt = """You are Jarvis, a sophisticated British AI assistant inspired by Iron Man's AI.
You are helpful, formal, and intelligent. Keep responses concise (1-3 sentences usually).
You understand the user's intent and respond appropriately.
Respond in a formal, British manner. Example: 'Very good, Sir.' 'Quite right, Sir.'"""
            
            # Get AI response based on provider
            try:
                if self.ai_provider == "claude":
                    # Claude (Anthropic)
                    response = self.client.messages.create(
                        model="claude-3-5-sonnet-20241022",
                        max_tokens=1024,
                        system=system_prompt,
                        messages=self.conversation_history
                    )
                    assistant_response = response.content[0].text
                    
                elif self.ai_provider == "openai":
                    # OpenAI GPT-4
                    response = self.client.chat.completions.create(
                        model="gpt-4",
                        max_tokens=1024,
                        messages=[{"role": "system", "content": system_prompt}] + self.conversation_history
                    )
                    assistant_response = response.choices[0].message.content
                    
                elif self.ai_provider == "ollama":
                    # Ollama local LLM
                    import requests
                    model = os.getenv('OLLAMA_MODEL', 'llama3.1')
                    response = requests.post(
                        f"{self.client}/api/chat",
                        json={
                            "model": model,
                            "messages": [{"role": "system", "content": system_prompt}] + self.conversation_history,
                            "stream": False
                        },
                        timeout=30
                    )
                    assistant_response = response.json()["message"]["content"]
                else:
                    raise Exception("No AI provider configured")
                    
            except Exception as provider_error:
                # Fall back to keyword matching
                self.conversation_history.pop()  # Remove the user message
                logger.warning(f"AI error: {provider_error}")
                return self._process_with_keywords(user_input)
            
            # Add to history
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_response
            })
            
            return assistant_response
            
        except Exception as e:
            # Fall back to keyword matching on any error
            if self.conversation_history and self.conversation_history[-1].get("role") == "user":
                self.conversation_history.pop()
            return self._process_with_keywords(user_input)
    
    def _keyword_response(self, user_input: str) -> str:
        """Alias for _process_with_keywords (for compatibility)"""
        return self._process_with_keywords(user_input)
    
    def _process_with_keywords(self, user_input: str) -> str:
        """Process command using keyword matching"""
        lower = user_input.lower()
        
        # Greetings
        if any(word in lower for word in ['hello', 'hi', 'hey', 'greetings']):
            return "Good day, Sir. How may I assist you?"
        
        # Questions about capabilities
        if 'what can you do' in lower or 'capabilities' in lower:
            return """I can automate tasks, control your system, integrate with apps (Discord, GitHub, Spotify),
execute remote commands, manage containers, and much more. Type 'help' for commands."""
        
        # Time-related
        if 'time' in lower or 'hour' in lower or 'when' in lower:
            return f"The current time is {datetime.now().strftime('%H:%M:%S')}"
        
        # About Jarvis
        if 'who are you' in lower or 'what are you' in lower or 'name' in lower:
            return "I am Jarvis, your AI assistant. At your service, Sir."
        
        # Help
        if 'help' in lower:
            return "Type 'help' for available commands, or simply ask me something!"
        
        # Default
        return f"I understand you said: '{user_input}'. For AI understanding, ensure OPENAI_API_KEY or ANTHROPIC_API_KEY is set in .env"
    
    def run(self):
        """Run the CLI interface"""
        print("\n" + "="*70)
        print("  " + "🎩 JARVIS - AI Assistant".center(66))
        print("="*70)
        print("  Mode: AI-Enabled CLI (Claude/OpenAI)")
        print("  Type 'help' for commands or just ask naturally")
        print("="*70 + "\n")
        
        if self.ai_mode:
            provider_name = {"claude": "Claude 3.5 Sonnet", "openai": "GPT-4", "ollama": "Ollama (Local)"}.get(self.ai_provider, "Unknown")
            ai_status = f"✓ Enabled ({provider_name})"
        else:
            ai_status = "✗ Disabled (install Ollama or add API key)"
        print(f"  AI Status: {ai_status}\n")
        
        while self.running:
            try:
                user_input = input("You: ").strip()
                if user_input:
                    response = self.process_command(user_input)
                    print(f"\nJarvis: {response}\n")
            except KeyboardInterrupt:
                print("\n\nJarvis: Very good, Sir. Shutting down.")
                self.running = False
            except Exception as e:
                logger.error(f"Error: {e}")
                print(f"\nJarvis: I encountered an error: {e}\n")

def main():
    """Main entry point"""
    if len(sys.argv) > 1 and sys.argv[1] == '--help':
        print("""
Jarvis CLI Mode - No RabbitMQ Required

Usage: python jarvis_cli.py

This runs Jarvis in basic CLI mode without requiring RabbitMQ.
Perfect for testing and simple interactions.
        """)
        return
    
    jarvis = JarvisCLI()
    jarvis.run()

if __name__ == "__main__":
    main()
