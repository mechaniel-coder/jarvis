"""
Docker Tool for Remote Worker
Manage Docker containers, execute commands in containers, list and stop containers
"""

import docker
from typing import Dict, Any
import logging
import json

logger = logging.getLogger(__name__)


class DockerManager:
    """Manages Docker operations with safety checks"""
    
    def __init__(self):
        self.clients = {}
    
    def get_client(self, host: str = 'localhost') -> docker.DockerClient:
        """Get or create Docker client"""
        if host in self.clients:
            return self.clients[host]
        
        try:
            if host == 'localhost':
                client = docker.from_env()
            else:
                # Remote Docker daemon
                client = docker.DockerClient(base_url=f'tcp://{host}:2375')
            
            self.clients[host] = client
            logger.info(f"Connected to Docker daemon at {host}")
            return client
            
        except Exception as e:
            raise Exception(f"Failed to connect to Docker daemon: {e}")


docker_manager = DockerManager()


def run_container(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run a Docker container
    Args: { image, command, name, detach, ports, environment, volumes, host }
    """
    image = args.get('image')
    command = args.get('command')
    name = args.get('name')
    detach = args.get('detach', True)
    ports = args.get('ports', {})
    environment = args.get('environment', {})
    volumes = args.get('volumes', {})
    host = args.get('host', 'localhost')
    
    if not image:
        raise ValueError("image is required")
    
    try:
        client = docker_manager.get_client(host)
        
        # Run container
        container = client.containers.run(
            image,
            command=command,
            name=name,
            detach=detach,
            ports=ports,
            environment=environment,
            volumes=volumes
        )
        
        return {
            'success': True,
            'container_id': container.id[:12],
            'container_name': container.name,
            'status': container.status,
            'image': image,
            'host': host
        }
        
    except Exception as e:
        raise Exception(f"Failed to run container: {e}")


def stop_container(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stop a Docker container
    Args: { container_id, timeout, host }
    """
    container_id = args.get('container_id')
    timeout = args.get('timeout', 10)
    host = args.get('host', 'localhost')
    
    if not container_id:
        raise ValueError("container_id is required")
    
    try:
        client = docker_manager.get_client(host)
        container = client.containers.get(container_id)
        
        container.stop(timeout=timeout)
        
        return {
            'success': True,
            'message': f"Stopped container {container_id}",
            'container_id': container.id[:12],
            'status': container.status,
            'host': host
        }
        
    except Exception as e:
        raise Exception(f"Failed to stop container: {e}")


def list_containers(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    List Docker containers
    Args: { all, host }
    """
    all_containers = args.get('all', True)
    host = args.get('host', 'localhost')
    
    try:
        client = docker_manager.get_client(host)
        containers = client.containers.list(all=all_containers)
        
        return {
            'success': True,
            'count': len(containers),
            'containers': [
                {
                    'id': c.id[:12],
                    'name': c.name,
                    'image': c.image.tags[0] if c.image.tags else c.image.id[:12],
                    'status': c.status,
                    'ports': c.ports,
                    'created': c.attrs['Created']
                }
                for c in containers
            ],
            'host': host
        }
        
    except Exception as e:
        raise Exception(f"Failed to list containers: {e}")


def exec_command(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute command inside container
    Args: { container_id, command, timeout, host }
    """
    container_id = args.get('container_id')
    command = args.get('command')
    timeout = args.get('timeout', 30)
    host = args.get('host', 'localhost')
    
    if not container_id or not command:
        raise ValueError("container_id and command are required")
    
    try:
        client = docker_manager.get_client(host)
        container = client.containers.get(container_id)
        
        exit_code, output = container.exec_run(command, stdout=True, stderr=True)
        
        return {
            'success': exit_code == 0,
            'output': output.decode('utf-8') if isinstance(output, bytes) else output,
            'exit_code': exit_code,
            'container_id': container.id[:12],
            'command': command,
            'host': host
        }
        
    except Exception as e:
        raise Exception(f"Failed to execute command in container: {e}")


def get_container_logs(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get container logs
    Args: { container_id, tail, host }
    """
    container_id = args.get('container_id')
    tail = args.get('tail', 100)
    host = args.get('host', 'localhost')
    
    if not container_id:
        raise ValueError("container_id is required")
    
    try:
        client = docker_manager.get_client(host)
        container = client.containers.get(container_id)
        
        logs = container.logs(tail=tail, decode=True)
        
        return {
            'success': True,
            'logs': logs,
            'container_id': container.id[:12],
            'host': host
        }
        
    except Exception as e:
        raise Exception(f"Failed to get container logs: {e}")


def build_image(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build Docker image from Dockerfile
    Args: { dockerfile_path, tag, host }
    """
    dockerfile_path = args.get('dockerfile_path')
    tag = args.get('tag')
    host = args.get('host', 'localhost')
    
    if not dockerfile_path or not tag:
        raise ValueError("dockerfile_path and tag are required")
    
    try:
        client = docker_manager.get_client(host)
        
        from pathlib import Path
        dockerfile_dir = str(Path(dockerfile_path).parent)
        
        image, build_logs = client.images.build(
            fileobj=open(dockerfile_path, 'rb'),
            tag=tag,
            path=dockerfile_dir
        )
        
        return {
            'success': True,
            'image_id': image.id[:12],
            'tag': tag,
            'host': host,
            'message': f"Successfully built image {tag}"
        }
        
    except Exception as e:
        raise Exception(f"Failed to build Docker image: {e}")
