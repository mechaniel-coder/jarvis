"""
Jarvis Main Orchestrator
Central coordinator that ties everything together
Integrates intent parsing, workflow planning, multi-worker execution, and voice I/O
"""
import yaml
import sys
import logging
import threading
from pathlib import Path
from typing import Optional, Callable

# Add to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from orchestrator.intent_parser.intent_parser import IntentParser, SimpleIntentParser
from orchestrator.planner.planner import Planner
from orchestrator.workflow_engine.engine import WorkflowEngine
from orchestrator.registry.tools_registry import ToolRegistry
from orchestrator.state_store.state_store import StateStore
from orchestrator.schemas import WorkflowPlan, JarvisResponse

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JarvisOrchestrator:
    """Main orchestrator for Jarvis automation platform"""
    
    def __init__(self, config_path: str = "config/jarvis.yaml", enable_voice: bool = True):
        logger.info("[Jarvis] Initializing orchestrator...")
        
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
            
        # Initialize components
        self.registry = ToolRegistry()
        self.state_store = StateStore()
        self.planner = Planner(self.registry)
        self.voice_interface: Optional[object] = None
        
        # Initialize intent parser
        llm_config = self.config.get('llm', {})
        try:
            self.intent_parser = IntentParser(
                provider=llm_config.get('provider', 'openai'),
                model=llm_config.get('model', 'gpt-4-turbo-preview')
            )
            logger.info("[Jarvis] Using LLM-based intent parser")
        except Exception as e:
            logger.warning(f"[Jarvis] LLM parser failed: {e}, using pattern-based parser")
            self.intent_parser = SimpleIntentParser()
            
        # Initialize workflow engine
        self.engine = WorkflowEngine(
            self.config['rabbitmq'],
            self.state_store,
            self.registry
        )
        
        # Initialize voice interface if enabled
        if enable_voice:
            self._initialize_voice()
        
        logger.info("[Jarvis] Orchestrator ready")
    
    def _initialize_voice(self):
        """Initialize voice interface (hotword + STT + TTS)"""
        try:
            from interface.voice import create_voice_interface
            
            logger.info("[Jarvis] Initializing voice interface...")
            self.voice_interface = create_voice_interface(
                command_callback=self._on_voice_command,
                use_hotword=self.config.get('voice', {}).get('use_hotword', True),
                use_push_to_talk=self.config.get('voice', {}).get('use_push_to_talk', True),
                use_edge_tts=self.config.get('voice', {}).get('use_edge_tts', True),
                hotkey=self.config.get('voice', {}).get('hotkey', 'alt+shift+v')
            )
            logger.info("[Jarvis] Voice interface initialized")
        except Exception as e:
            logger.warning(f"[Jarvis] Voice interface failed: {e}")
            logger.info("[Jarvis] Continuing without voice support")
    
    def _on_voice_command(self, command: str):
        """Process voice command"""
        try:
            logger.info(f"[Jarvis] Voice command: {command}")
            
            # Execute command
            result = self.execute(command)
            
            if self.voice_interface:
                self.voice_interface.speak_with_persona(
                    'task_complete',
                    f"Workflow {result} has been initiated."
                )
        except Exception as e:
            logger.error(f"[Jarvis] Voice command error: {e}")
            if self.voice_interface:
                self.voice_interface.speak_with_persona(
                    'error',
                    f"An error occurred: {str(e)}"
                )
    
    def execute(self, user_input: str) -> str:
        """Execute a command and return workflow ID"""
        try:
            # Announce processing
            logger.info(f"[Jarvis] Processing: {user_input}")
            
            # Parse intent
            actions = self.intent_parser.parse(user_input)
            
            # Plan execution
            plan_dict = self.planner.plan(actions)
            
            # Create workflow
            workflow = WorkflowPlan.create(
                description=user_input,
                steps=plan_dict['steps'],
                dependencies=plan_dict['dependencies']
            )
            
            # Log workflow start
            self.state_store.create_workflow(
                workflow_id=workflow.id,
                description=user_input,
                state='planning'
            )
            
            # Execute
            self.engine.connect()
            workflow_id = self.engine.execute_workflow(workflow)
            
            # Log completion
            self.state_store.log_message(
                workflow_id=workflow_id,
                message=JarvisResponse.workflow_completed(user_input),
                level='info'
            )
            
            logger.info(f"[Jarvis] Workflow {workflow_id} initiated")
            return workflow_id
            
        except Exception as e:
            logger.error(f"[Jarvis] Execution error: {e}")
            raise
    
    def start_voice(self):
        """Start voice interface"""
        if not self.voice_interface:
            logger.error("[Jarvis] Voice interface not initialized")
            return False
        
        try:
            success = self.voice_interface.start()
            if success:
                logger.info("[Jarvis] Voice interface started")
                # Keep running
                try:
                    while True:
                        import time
                        time.sleep(1)
                except KeyboardInterrupt:
                    self.voice_interface.stop()
                    logger.info("[Jarvis] Voice interface stopped")
            return success
        except Exception as e:
            logger.error(f"[Jarvis] Voice startup error: {e}")
            return False
    
    def start_cli(self):
        """Start CLI interface"""
        logger.info("[Jarvis] Starting CLI interface...")
        
        try:
            from interface.cli.jarvisctl import JarvisCLI
            cli = JarvisCLI(self)
            cli.interactive_mode()
        except Exception as e:
            logger.error(f"[Jarvis] CLI error: {e}")
    
    def shutdown(self):
        """Graceful shutdown"""
        logger.info("[Jarvis] Shutting down...")
        
        if self.voice_interface:
            self.voice_interface.stop()
        
        self.engine.disconnect()
        logger.info("[Jarvis] Shutdown complete")
        
        # TODO: Implement API server for receiving commands
        # For now, this is handled by CLI or voice interfaces
        
        try:
            import time
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[Jarvis] Shutting down orchestrator")


if __name__ == "__main__":
    orchestrator = JarvisOrchestrator()
    orchestrator.start()
