"""
Jarvis Python Worker
Handles system-level automation tasks
"""
import pika
import json
import time
import sys
import importlib
from pathlib import Path
from typing import Dict, Any

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from orchestrator.schemas import TaskMessage, ResultMessage


class PythonWorker:
    """Worker for Python-based system tools"""
    
    def __init__(self, rabbitmq_config: Dict[str, Any]):
        self.config = rabbitmq_config
        self.connection = None
        self.channel = None
        self.tools = {}
        self.load_tools()
        
    def load_tools(self):
        """Dynamically load all tool modules"""
        tools_dir = Path(__file__).parent / 'tools'
        
        for tool_file in tools_dir.glob('*.py'):
            if tool_file.stem == '__init__':
                continue
                
            module_name = f'workers.python.tools.{tool_file.stem}'
            try:
                module = importlib.import_module(module_name)
                self.tools[tool_file.stem] = module
                print(f"[Jarvis Python Worker] Loaded tool: {tool_file.stem}")
            except Exception as e:
                print(f"[Jarvis Python Worker] Error loading {tool_file.stem}: {e}")
                
    def connect(self):
        """Connect to RabbitMQ"""
        credentials = pika.PlainCredentials(
            self.config['username'],
            self.config['password']
        )
        
        parameters = pika.ConnectionParameters(
            host=self.config['host'],
            port=self.config['port'],
            virtual_host=self.config.get('virtual_host', '/'),
            credentials=credentials,
            heartbeat=self.config.get('heartbeat', 60)
        )
        
        self.connection = pika.BlockingConnection(parameters)
        self.channel = self.connection.channel()
        self.channel.basic_qos(prefetch_count=1)
        
        print("[Jarvis Python Worker] Connected to RabbitMQ")
        
    def subscribe_to_queues(self):
        """Subscribe to all Python tool queues"""
        # Import tools registry to get queue names
        import yaml
        
        with open('config/tools.yaml', 'r') as f:
            tools_config = yaml.safe_load(f)
            
        python_tools = tools_config.get('python', {})
        
        for tool_name, tool_config in python_tools.items():
            queue = tool_config['queue']
            self.channel.queue_declare(queue=queue, durable=True)
            
            self.channel.basic_consume(
                queue=queue,
                on_message_callback=self.process_task
            )
            
            print(f"[Jarvis Python Worker] Subscribed to {queue}")
            
    def process_task(self, ch, method, properties, body):
        """Process a task message"""
        start_time = time.time()
        
        try:
            # Parse task
            task_data = json.loads(body)
            task = TaskMessage(**task_data)
            
            print(f"[Jarvis Python Worker] Processing {task.step_id}: {task.tool}")
            
            # Extract tool info
            tool_parts = task.tool.split('.')
            if len(tool_parts) != 2:
                raise ValueError(f"Invalid tool name: {task.tool}")
                
            worker_type, tool_name = tool_parts
            
            if worker_type != 'python':
                raise ValueError(f"Wrong worker type: {worker_type}")
                
            # Execute tool
            result = self.execute_tool(tool_name, task.args)
            
            execution_time = time.time() - start_time
            
            # Create success result
            result_msg = ResultMessage.success(
                workflow_id=task.workflow_id,
                step_id=task.step_id,
                tool=task.tool,
                output=result,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # Create error result
            result_msg = ResultMessage.error(
                workflow_id=task.workflow_id,
                step_id=task.step_id,
                tool=task.tool,
                error=str(e),
                execution_time=execution_time
            )
            
            print(f"[Jarvis Python Worker] Error: {e}")
            
        # Send result back
        self.send_result(result_msg, properties.reply_to)
        
        # Acknowledge message
        ch.basic_ack(delivery_tag=method.delivery_tag)
        
    def execute_tool(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool function"""
        # Map tool names to module names and functions
        tool_map = {
            'open_app': ('open_app', 'open_app'),
            'close_app': ('open_app', 'close_app'),
            'run_command': ('run_command', 'run_command'),
            'read_file': ('files', 'read_file'),
            'write_file': ('files', 'write_file'),
            'delete_file': ('files', 'delete_file'),
            'list_files': ('files', 'list_files'),
            'move_file': ('files', 'move_file'),
            'type_text': ('keyboard_mouse', 'type_text'),
            'press_key': ('keyboard_mouse', 'press_key'),
            'click_mouse': ('keyboard_mouse', 'click_mouse')
        }
        
        if tool_name not in tool_map:
            raise ValueError(f"Unknown tool: {tool_name}")
            
        module_name, func_name = tool_map[tool_name]
        
        if module_name not in self.tools:
            raise ValueError(f"Tool module not loaded: {module_name}")
            
        module = self.tools[module_name]
        func = getattr(module, func_name)
        
        # Execute function
        return func(**args)
        
    def send_result(self, result: ResultMessage, reply_to: str):
        """Send result back to orchestrator"""
        self.channel.basic_publish(
            exchange='',
            routing_key=reply_to,
            body=json.dumps(result.to_dict())
        )
        
    def start(self):
        """Start the worker"""
        print("[Jarvis Python Worker] Starting...")
        self.connect()
        self.subscribe_to_queues()
        print("[Jarvis Python Worker] Ready and waiting for tasks")
        
        try:
            self.channel.start_consuming()
        except KeyboardInterrupt:
            print("\n[Jarvis Python Worker] Shutting down...")
            self.channel.stop_consuming()
            self.connection.close()


if __name__ == "__main__":
    import yaml
    
    # Load config
    with open('config/jarvis.yaml', 'r') as f:
        config = yaml.safe_load(f)
        
    worker = PythonWorker(config['rabbitmq'])
    worker.start()
