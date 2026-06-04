"""
Jarvis CLI Interface (jarvisctl)
Command-line interface for Jarvis automation platform
"""
import sys
import yaml
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from orchestrator.intent_parser.intent_parser import IntentParser, SimpleIntentParser
from orchestrator.planner.planner import Planner
from orchestrator.workflow_engine.engine import WorkflowEngine
from orchestrator.registry.tools_registry import ToolRegistry
from orchestrator.state_store.state_store import StateStore
from orchestrator.schemas import WorkflowPlan, JarvisResponse


class JarvisCLI:
    """Command-line interface for Jarvis"""
    
    def __init__(self, config_path: str = "config/jarvis.yaml"):
        self.load_config(config_path)
        self.registry = ToolRegistry()
        self.state_store = StateStore()
        self.planner = Planner(self.registry)
        
        # Initialize intent parser
        llm_config = self.config.get('llm', {})
        provider = llm_config.get('provider', 'openai')
        
        # Try LLM parser, fall back to simple parser if no API key
        try:
            self.intent_parser = IntentParser(
                provider=provider,
                model=llm_config.get('model', 'gpt-4-turbo-preview')
            )
            self.use_llm = True
        except:
            print("[Jarvis] Using simple pattern-based parser (no LLM)")
            self.intent_parser = SimpleIntentParser()
            self.use_llm = False
            
        self.engine = WorkflowEngine(
            self.config['rabbitmq'],
            self.state_store,
            self.registry
        )
        
    def load_config(self, config_path: str):
        """Load configuration"""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
            
    def process_command(self, user_input: str) -> str:
        """
        Process a natural language command
        
        Returns: Jarvis response message
        """
        print(f"\n[You] {user_input}")
        print(f"[Jarvis] Analyzing command...")
        
        # Parse intent
        if self.use_llm:
            actions = self.intent_parser.parse(user_input)
        else:
            actions = self.intent_parser.parse(user_input)
            
        if not actions:
            return "I'm not sure how to help with that. Could you rephrase your request?"
            
        print(f"[Jarvis] Parsed into {len(actions)} action(s)")
        
        # Plan execution
        plan_dict = self.planner.plan(actions)
        
        if not plan_dict['steps']:
            return "I couldn't create a valid execution plan for that request."
            
        print(f"[Jarvis] Created execution plan with {len(plan_dict['steps'])} step(s)")
        
        # Create workflow
        workflow = WorkflowPlan.create(
            description=user_input,
            steps=plan_dict['steps'],
            dependencies=plan_dict['dependencies']
        )
        
        # Check for confirmation requirements
        confirmation_steps = [
            step for step in workflow.steps 
            if step.get('requires_confirmation', False)
        ]
        
        if confirmation_steps:
            print(f"\n[Jarvis] This workflow includes potentially destructive actions:")
            for step in confirmation_steps:
                print(f"  - {step['description']}")
            confirm = input("\n[Jarvis] Shall I proceed? (yes/no): ")
            
            if confirm.lower() not in ['yes', 'y']:
                return "Command cancelled."
                
        # Execute workflow
        print(f"\n[Jarvis] I'll begin now.\n")
        
        try:
            self.engine.connect()
            workflow_id = self.engine.execute_workflow(workflow)
            
            # Get final status
            final_state = self.state_store.get_workflow(workflow_id)
            
            if final_state['status'] == 'completed':
                return JarvisResponse.workflow_completed(user_input)
            elif final_state['status'] == 'failed':
                error = final_state.get('error', 'Unknown error')
                return JarvisResponse.workflow_failed(user_input, error)
            else:
                return f"Workflow is {final_state['status']}."
                
        except Exception as e:
            return f"An error occurred: {str(e)}"
        finally:
            self.engine.close()
            
    def interactive_mode(self):
        """Run in interactive mode"""
        print("""
╔═══════════════════════════════════════════════════════════╗
║                       J A R V I S                         ║
║          Distributed AI Automation Platform               ║
╚═══════════════════════════════════════════════════════════╝

Type your commands or 'exit' to quit.
Examples:
  - "Open notepad"
  - "List files in C:\\Users\\Downloads"
  - "Clean my downloads folder"
""")
        
        while True:
            try:
                user_input = input("\n[You] ").strip()
                
                if not user_input:
                    continue
                    
                if user_input.lower() in ['exit', 'quit', 'q']:
                    print("\n[Jarvis] Shutting down. Systems nominal.")
                    break
                    
                if user_input.lower() in ['help', '?']:
                    self.show_help()
                    continue
                    
                response = self.process_command(user_input)
                print(f"\n[Jarvis] {response}")
                
            except KeyboardInterrupt:
                print("\n\n[Jarvis] Interrupted. Shutting down.")
                break
            except Exception as e:
                print(f"\n[ERROR] {e}")
                
    def show_help(self):
        """Show help message"""
        print("""
Available commands:

System Control:
  - "Open <app>"               Open an application
  - "Close <app>"              Close an application
  - "Run command <cmd>"        Execute a shell command

File Operations:
  - "List files in <path>"     List files in directory
  - "Read file <path>"         Read file contents
  - "Write to file <path>"     Write to a file
  - "Delete file <path>"       Delete a file
  - "Move <src> to <dst>"      Move/rename file

Keyboard/Mouse:
  - "Type <text>"              Type text
  - "Press <key>"              Press a key
  - "Click at <x> <y>"         Click mouse

Type 'exit' to quit.
""")


def main():
    """Main entry point"""
    if len(sys.argv) > 1:
        # Command-line mode
        command = ' '.join(sys.argv[1:])
        cli = JarvisCLI()
        response = cli.process_command(command)
        print(f"\n[Jarvis] {response}\n")
    else:
        # Interactive mode
        cli = JarvisCLI()
        cli.interactive_mode()


if __name__ == "__main__":
    main()
