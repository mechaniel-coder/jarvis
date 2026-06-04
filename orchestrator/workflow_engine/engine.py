"""
Jarvis Workflow Engine
Coordinates workflow execution via RabbitMQ
"""
import pika
import json
import time
from typing import Dict, Any, List, Optional
from orchestrator.schemas import TaskMessage, ResultMessage, WorkflowPlan, JarvisResponse
from orchestrator.state_store.state_store import StateStore
from orchestrator.registry.tools_registry import ToolRegistry


class WorkflowEngine:
    """Executes workflows by publishing tasks to RabbitMQ and coordinating results"""
    
    def __init__(self, rabbitmq_config: Dict[str, Any], 
                 state_store: StateStore,
                 registry: ToolRegistry):
        self.config = rabbitmq_config
        self.state_store = state_store
        self.registry = registry
        self.connection = None
        self.channel = None
        self.active_workflows: Dict[str, WorkflowPlan] = {}
        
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
        print("[Jarvis] Workflow engine connected to RabbitMQ")
        
    def execute_workflow(self, workflow_plan: WorkflowPlan) -> str:
        """
        Execute a workflow by publishing tasks to RabbitMQ
        Returns workflow_id
        """
        workflow_id = workflow_plan.workflow_id
        self.active_workflows[workflow_id] = workflow_plan
        
        # Create workflow in state store
        self.state_store.create_workflow(
            workflow_id,
            workflow_plan.description,
            workflow_plan.requested_by
        )
        
        # Log start
        self.state_store.log_message(
            workflow_id,
            "INFO",
            f"Jarvis: Workflow {workflow_id} initiated"
        )
        
        # Update status to running
        self.state_store.update_workflow_status(workflow_id, 'running')
        
        # Set up result listener
        result_queue = f"jarvis.results.workflow.{workflow_id}"
        self.channel.queue_declare(queue=result_queue, auto_delete=True)
        
        # Publish initial steps (those with no dependencies)
        ready_steps = self._get_ready_steps(workflow_plan)
        
        for step in ready_steps:
            self._publish_step(workflow_id, step)
            
        # Start consuming results
        self._consume_results(workflow_id, result_queue)
        
        return workflow_id
        
    def _get_ready_steps(self, workflow_plan: WorkflowPlan) -> List[Dict[str, Any]]:
        """Get steps that have no pending dependencies"""
        ready = []
        dependencies = workflow_plan.dependencies
        
        for step in workflow_plan.steps:
            step_id = step['step_id']
            deps = dependencies.get(step_id, [])
            
            if not deps:  # No dependencies
                ready.append(step)
                
        return ready
        
    def _publish_step(self, workflow_id: str, step: Dict[str, Any]):
        """Publish a step task to its queue"""
        tool = step['tool']
        step_id = step['step_id']
        queue = step['queue']
        args = step['args']
        requires_confirmation = step.get('requires_confirmation', False)
        
        # Add step to state store
        self.state_store.add_step(workflow_id, step_id, tool, args)
        
        # Create task message
        task = TaskMessage.create(
            workflow_id=workflow_id,
            step_id=step_id,
            tool=tool,
            args=args,
            requires_confirmation=requires_confirmation
        )
        
        # Publish to tool's queue
        self.channel.queue_declare(queue=queue, durable=True)
        
        self.channel.basic_publish(
            exchange='',
            routing_key=queue,
            body=json.dumps(task.to_dict()),
            properties=pika.BasicProperties(
                delivery_mode=2,  # persistent
                reply_to=task.reply_to
            )
        )
        
        self.state_store.log_message(
            workflow_id,
            "INFO",
            f"Jarvis: Published {step_id} ({tool}) to {queue}"
        )
        
        print(f"[Jarvis] Published {step_id} to {queue}")
        
    def _consume_results(self, workflow_id: str, result_queue: str):
        """Consume results from workers"""
        workflow_plan = self.active_workflows[workflow_id]
        completed_steps = set()
        total_steps = len(workflow_plan.steps)
        
        def callback(ch, method, properties, body):
            result_data = json.loads(body)
            step_id = result_data['step_id']
            status = result_data['status']
            
            # Update step in state store
            self.state_store.update_step(
                workflow_id,
                step_id,
                status,
                result_data.get('output'),
                result_data.get('error'),
                result_data.get('execution_time')
            )
            
            if status == 'success':
                completed_steps.add(step_id)
                self.state_store.log_message(
                    workflow_id,
                    "INFO",
                    f"Jarvis: Step {step_id} completed successfully"
                )
                
                # Check for next steps
                next_steps = self._get_next_steps(workflow_plan, completed_steps)
                for step in next_steps:
                    self._publish_step(workflow_id, step)
                    
            elif status == 'error':
                error_msg = result_data.get('error', 'Unknown error')
                self.state_store.log_message(
                    workflow_id,
                    "ERROR",
                    f"Jarvis: Step {step_id} failed - {error_msg}"
                )
                
                # Mark workflow as failed
                self.state_store.update_workflow_status(
                    workflow_id,
                    'failed',
                    error=error_msg
                )
                
                ch.basic_ack(delivery_tag=method.delivery_tag)
                ch.stop_consuming()
                return
                
            # Check if workflow is complete
            if len(completed_steps) == total_steps:
                self.state_store.update_workflow_status(workflow_id, 'completed')
                self.state_store.log_message(
                    workflow_id,
                    "INFO",
                    "Jarvis: Workflow completed successfully"
                )
                ch.stop_consuming()
                
            ch.basic_ack(delivery_tag=method.delivery_tag)
            
        self.channel.basic_consume(
            queue=result_queue,
            on_message_callback=callback
        )
        
        print(f"[Jarvis] Listening for results on {result_queue}")
        self.channel.start_consuming()
        
    def _get_next_steps(self, workflow_plan: WorkflowPlan, 
                       completed: set) -> List[Dict[str, Any]]:
        """Get steps whose dependencies are now satisfied"""
        ready = []
        
        for step in workflow_plan.steps:
            step_id = step['step_id']
            
            # Skip if already completed or in progress
            if step_id in completed:
                continue
                
            # Check if all dependencies are completed
            deps = workflow_plan.dependencies.get(step_id, [])
            if all(dep in completed for dep in deps):
                ready.append(step)
                
        return ready
        
    def close(self):
        """Close RabbitMQ connection"""
        if self.connection:
            self.connection.close()
            print("[Jarvis] Workflow engine disconnected")


if __name__ == "__main__":
    # Test workflow engine (requires RabbitMQ running)
    import yaml
    
    # Load config
    with open('config/jarvis.yaml', 'r') as f:
        config = yaml.safe_load(f)
        
    from orchestrator.registry.tools_registry import ToolRegistry
    
    registry = ToolRegistry()
    state_store = StateStore()
    engine = WorkflowEngine(config['rabbitmq'], state_store, registry)
    
    try:
        engine.connect()
        print("Engine ready!")
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure RabbitMQ is running")
