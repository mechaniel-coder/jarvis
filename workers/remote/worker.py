"""
Remote Worker for Jarvis
Processes remote system tasks: SSH commands, Docker operations, AWS EC2 management
Listens to tools.remote.* queues and publishes results back
"""

import pika
import json
import importlib
import sys
from pathlib import Path
import logging
from typing import Dict, Any
from uuid import uuid4
import yaml
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [REMOTE-WORKER] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


class RemoteWorker:
    """Remote system worker for SSH, Docker, and EC2 operations"""
    
    def __init__(self):
        self.connection = None
        self.channel = None
        self.tools = {}
        self.config = {}
        self.worker_id = f"remote-worker-{str(uuid4())[:8]}"
        
    def initialize(self):
        """Initialize worker: load config, connect to RabbitMQ, load tools"""
        logger.info(f"Initializing Remote Worker...")
        
        try:
            # Load configuration
            config_path = Path(__file__).parent.parent.parent / "config" / "jarvis.yaml"
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
            
            # Connect to RabbitMQ
            rabbit_url = self.config.get('rabbitmq', {}).get('url', 'amqp://guest:guest@localhost:5672/')
            credentials = pika.PlainCredentials('guest', 'guest')
            parameters = pika.ConnectionParameters(
                host='localhost',
                port=5672,
                credentials=credentials,
                heartbeat=600,
                blocked_connection_timeout=300
            )
            
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()
            logger.info("Connected to RabbitMQ")
            
            # Load tool modules
            self.load_tools()
            
            # Subscribe to remote worker queues
            self.subscribe_to_queues()
            
            logger.info("Remote Worker ready to process tasks")
            
        except Exception as e:
            logger.error(f"Initialization error: {e}")
            sys.exit(1)
    
    def load_tools(self):
        """Dynamically load tool modules from tools directory"""
        tools_dir = Path(__file__).parent / "tools"
        
        for tool_file in tools_dir.glob("*.py"):
            if tool_file.name.startswith("_"):
                continue
            
            tool_name = tool_file.stem
            try:
                # Dynamically import module
                spec = importlib.util.spec_from_file_location(
                    f"workers.remote.tools.{tool_name}",
                    tool_file
                )
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                self.tools[tool_name] = module
                logger.info(f"Loaded tool: {tool_name}")
                
            except Exception as e:
                logger.error(f"Failed to load tool {tool_name}: {e}")
    
    def subscribe_to_queues(self):
        """Subscribe to all remote worker queues"""
        queues = [
            "tools.remote.ssh.run_command",
            "tools.remote.ssh.upload_file",
            "tools.remote.ssh.download_file",
            "tools.remote.ssh.exec_script",
            "tools.remote.docker.run_container",
            "tools.remote.docker.stop_container",
            "tools.remote.docker.list_containers",
            "tools.remote.docker.exec_command",
            "tools.remote.ec2.start_instance",
            "tools.remote.ec2.stop_instance",
            "tools.remote.ec2.list_instances",
            "tools.remote.ec2.create_instance"
        ]
        
        for queue_name in queues:
            try:
                self.channel.queue_declare(queue=queue_name, durable=True)
                self.channel.basic_qos(prefetch_count=1)
                self.channel.basic_consume(
                    queue=queue_name,
                    on_message_callback=self.process_task,
                    auto_ack=False
                )
                logger.info(f"Subscribed to {queue_name}")
            except Exception as e:
                logger.error(f"Failed to subscribe to {queue_name}: {e}")
    
    def process_task(self, ch, method, properties, body):
        """Process incoming task from RabbitMQ"""
        try:
            task_data = json.loads(body.decode())
            workflow_id = task_data.get('workflow_id')
            step_id = task_data.get('step_id')
            tool = task_data.get('tool')
            args = task_data.get('args', {})
            
            logger.info(f"Processing task: {tool} (workflow: {workflow_id})")
            
            # Extract tool name and function
            parts = tool.split('.')  # tools.remote.ssh.run_command
            tool_name = parts[2]  # ssh, docker, ec2
            function_name = parts[3]  # run_command, etc
            
            # Execute tool
            if tool_name not in self.tools:
                raise ValueError(f"Tool module not found: {tool_name}")
            
            tool_module = self.tools[tool_name]
            if not hasattr(tool_module, function_name):
                raise ValueError(f"Function not found: {function_name} in {tool_name}")
            
            func = getattr(tool_module, function_name)
            result = func(args)
            
            # Send success result
            result_msg = {
                'workflow_id': workflow_id,
                'step_id': step_id,
                'tool': tool,
                'status': 'success',
                'output': result,
                'timestamp': datetime.utcnow().isoformat(),
                'worker_id': self.worker_id
            }
            
            self.send_result(result_msg, properties.reply_to or 'orchestrator.results')
            ch.basic_ack(delivery_tag=method.delivery_tag)
            
        except Exception as e:
            logger.error(f"Task error: {e}")
            
            task_data = json.loads(body.decode())
            error_msg = {
                'workflow_id': task_data.get('workflow_id'),
                'step_id': task_data.get('step_id'),
                'tool': task_data.get('tool'),
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat(),
                'worker_id': self.worker_id
            }
            
            self.send_result(error_msg, task_data.get('reply_to', 'orchestrator.results'))
            ch.basic_ack(delivery_tag=method.delivery_tag)
    
    def send_result(self, result_msg: Dict[str, Any], queue: str):
        """Send result back to orchestrator"""
        try:
            self.channel.queue_declare(queue=queue, durable=True)
            self.channel.basic_publish(
                exchange='',
                routing_key=queue,
                body=json.dumps(result_msg),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Make message persistent
                )
            )
        except Exception as e:
            logger.error(f"Failed to send result: {e}")
    
    def start(self):
        """Start processing tasks"""
        logger.info(f"Starting message loop...")
        try:
            self.channel.start_consuming()
        except KeyboardInterrupt:
            self.shutdown()
        except Exception as e:
            logger.error(f"Consumer error: {e}")
            self.shutdown()
    
    def shutdown(self):
        """Graceful shutdown"""
        logger.info("Shutting down Remote Worker...")
        if self.channel:
            self.channel.stop_consuming()
            self.channel.close()
        if self.connection:
            self.connection.close()
        sys.exit(0)


if __name__ == "__main__":
    worker = RemoteWorker()
    worker.initialize()
    worker.start()
