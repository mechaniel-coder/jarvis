"""
SSH Tool for Remote Worker
Execute commands, upload/download files, run scripts on remote servers
"""

import paramiko
import os
from pathlib import Path
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class SSHManager:
    """Manages SSH connections with host validation"""
    
    # Whitelist of approved SSH hosts (for safety)
    APPROVED_HOSTS = {
        'production': {'host': os.getenv('SSH_PROD_HOST', 'prod-server.example.com'), 'port': 22, 'user': os.getenv('SSH_PROD_USER', 'jarvis')},
        'staging': {'host': os.getenv('SSH_STAGE_HOST', 'stage-server.example.com'), 'port': 22, 'user': os.getenv('SSH_STAGE_USER', 'jarvis')},
        'dev': {'host': os.getenv('SSH_DEV_HOST', 'localhost'), 'port': 22, 'user': os.getenv('SSH_DEV_USER', 'jarvis')},
    }
    
    def __init__(self):
        self.clients = {}
    
    def get_connection(self, host_key: str) -> paramiko.SSHClient:
        """Get or create SSH connection to approved host"""
        if host_key not in self.APPROVED_HOSTS:
            raise ValueError(f"Host '{host_key}' not in approved whitelist")
        
        if host_key in self.clients:
            return self.clients[host_key]
        
        host_info = self.APPROVED_HOSTS[host_key]
        
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        try:
            # Try key-based auth first
            key_path = Path.home() / '.ssh' / f'id_rsa_{host_key}'
            if key_path.exists():
                client.connect(
                    hostname=host_info['host'],
                    port=host_info['port'],
                    username=host_info['user'],
                    key_filename=str(key_path),
                    timeout=10
                )
            else:
                # Fall back to password from env
                password = os.getenv(f'SSH_{host_key.upper()}_PASS')
                if not password:
                    raise ValueError(f"No SSH credentials for {host_key}")
                
                client.connect(
                    hostname=host_info['host'],
                    port=host_info['port'],
                    username=host_info['user'],
                    password=password,
                    timeout=10
                )
            
            self.clients[host_key] = client
            logger.info(f"Connected to {host_key}: {host_info['host']}")
            return client
            
        except Exception as e:
            raise Exception(f"Failed to connect to {host_key}: {e}")
    
    def close(self, host_key: str):
        """Close SSH connection"""
        if host_key in self.clients:
            self.clients[host_key].close()
            del self.clients[host_key]


ssh_manager = SSHManager()


def run_command(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run command on remote server via SSH
    Args: { host_key, command, timeout }
    """
    host_key = args.get('host_key')
    command = args.get('command')
    timeout = args.get('timeout', 30)
    
    if not host_key or not command:
        raise ValueError("host_key and command are required")
    
    try:
        client = ssh_manager.get_connection(host_key)
        stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
        
        output = stdout.read().decode('utf-8').strip()
        error = stderr.read().decode('utf-8').strip()
        exit_code = stdout.channel.recv_exit_status()
        
        return {
            'success': exit_code == 0,
            'output': output,
            'error': error,
            'exit_code': exit_code,
            'host': host_key,
            'command': command
        }
        
    except Exception as e:
        raise Exception(f"SSH command execution failed: {e}")


def upload_file(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Upload file to remote server
    Args: { host_key, local_path, remote_path }
    """
    host_key = args.get('host_key')
    local_path = args.get('local_path')
    remote_path = args.get('remote_path')
    
    if not all([host_key, local_path, remote_path]):
        raise ValueError("host_key, local_path, and remote_path are required")
    
    local_file = Path(local_path)
    if not local_file.exists():
        raise ValueError(f"Local file not found: {local_path}")
    
    try:
        client = ssh_manager.get_connection(host_key)
        sftp = client.open_sftp()
        sftp.put(str(local_file), remote_path)
        sftp.close()
        
        return {
            'success': True,
            'message': f"Uploaded {local_path} to {host_key}:{remote_path}",
            'local_path': local_path,
            'remote_path': remote_path,
            'host': host_key
        }
        
    except Exception as e:
        raise Exception(f"SSH file upload failed: {e}")


def download_file(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Download file from remote server
    Args: { host_key, remote_path, local_path }
    """
    host_key = args.get('host_key')
    remote_path = args.get('remote_path')
    local_path = args.get('local_path')
    
    if not all([host_key, remote_path, local_path]):
        raise ValueError("host_key, remote_path, and local_path are required")
    
    try:
        client = ssh_manager.get_connection(host_key)
        sftp = client.open_sftp()
        
        # Create local directory if needed
        local_file = Path(local_path)
        local_file.parent.mkdir(parents=True, exist_ok=True)
        
        sftp.get(remote_path, str(local_file))
        sftp.close()
        
        return {
            'success': True,
            'message': f"Downloaded {host_key}:{remote_path} to {local_path}",
            'remote_path': remote_path,
            'local_path': local_path,
            'host': host_key
        }
        
    except Exception as e:
        raise Exception(f"SSH file download failed: {e}")


def exec_script(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Upload and execute script on remote server
    Args: { host_key, script_path, remote_dir }
    """
    host_key = args.get('host_key')
    script_path = args.get('script_path')
    remote_dir = args.get('remote_dir', '/tmp')
    
    if not host_key or not script_path:
        raise ValueError("host_key and script_path are required")
    
    script_file = Path(script_path)
    if not script_file.exists():
        raise ValueError(f"Script not found: {script_path}")
    
    try:
        # Upload script
        remote_script = f"{remote_dir}/{script_file.name}"
        upload_result = upload_file({
            'host_key': host_key,
            'local_path': script_path,
            'remote_path': remote_script
        })
        
        if not upload_result['success']:
            raise Exception("Failed to upload script")
        
        # Make executable and run
        client = ssh_manager.get_connection(host_key)
        client.exec_command(f"chmod +x {remote_script}")
        stdin, stdout, stderr = client.exec_command(f"bash {remote_script}")
        
        output = stdout.read().decode('utf-8').strip()
        error = stderr.read().decode('utf-8').strip()
        exit_code = stdout.channel.recv_exit_status()
        
        # Clean up
        client.exec_command(f"rm {remote_script}")
        
        return {
            'success': exit_code == 0,
            'output': output,
            'error': error,
            'exit_code': exit_code,
            'host': host_key,
            'script': script_file.name
        }
        
    except Exception as e:
        raise Exception(f"SSH script execution failed: {e}")
