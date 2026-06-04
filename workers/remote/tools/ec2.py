"""
AWS EC2 Tool for Remote Worker
Manage EC2 instances, start/stop servers, list instances
"""

import boto3
from typing import Dict, Any
import logging
import os

logger = logging.getLogger(__name__)


class EC2Manager:
    """Manages AWS EC2 operations"""
    
    def __init__(self):
        self.clients = {}
        self.init_boto3()
    
    def init_boto3(self):
        """Initialize boto3 with AWS credentials"""
        # Credentials expected from environment or ~/.aws/credentials
        access_key = os.getenv('AWS_ACCESS_KEY_ID')
        secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        region = os.getenv('AWS_REGION', 'us-east-1')
        
        try:
            if access_key and secret_key:
                self.ec2 = boto3.resource(
                    'ec2',
                    region_name=region,
                    aws_access_key_id=access_key,
                    aws_secret_access_key=secret_key
                )
            else:
                # Use default credentials
                self.ec2 = boto3.resource('ec2', region_name=region)
            
            logger.info(f"Connected to AWS EC2 in region {region}")
        except Exception as e:
            raise Exception(f"Failed to initialize AWS EC2: {e}")
    
    def get_instance_by_id_or_tag(self, identifier: str) -> boto3.resources.factory.ec2.Instance:
        """Get EC2 instance by ID or tag"""
        instances = self.ec2.instances.all()
        
        for instance in instances:
            # Check by instance ID
            if instance.id == identifier:
                return instance
            
            # Check by Name tag
            if instance.tags:
                for tag in instance.tags:
                    if tag['Key'] == 'Name' and tag['Value'] == identifier:
                        return instance
        
        raise ValueError(f"Instance not found: {identifier}")


ec2_manager = EC2Manager()


def start_instance(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Start EC2 instance
    Args: { instance_id, wait }
    """
    instance_id = args.get('instance_id')
    wait = args.get('wait', False)
    
    if not instance_id:
        raise ValueError("instance_id is required")
    
    try:
        instance = ec2_manager.get_instance_by_id_or_tag(instance_id)
        
        instance.start()
        
        if wait:
            waiter = ec2_manager.ec2.meta.client.get_waiter('instance_running')
            waiter.wait(InstanceIds=[instance.id])
        
        instance.reload()
        
        return {
            'success': True,
            'instance_id': instance.id,
            'instance_name': next((tag['Value'] for tag in instance.tags if tag['Key'] == 'Name'), None),
            'state': instance.state['Name'],
            'public_ip': instance.public_ip_address,
            'private_ip': instance.private_ip_address,
            'message': f"Started instance {instance.id}"
        }
        
    except Exception as e:
        raise Exception(f"Failed to start instance: {e}")


def stop_instance(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stop EC2 instance
    Args: { instance_id, force, wait }
    """
    instance_id = args.get('instance_id')
    force = args.get('force', False)
    wait = args.get('wait', False)
    
    if not instance_id:
        raise ValueError("instance_id is required")
    
    try:
        instance = ec2_manager.get_instance_by_id_or_tag(instance_id)
        
        if force:
            instance.terminate()
        else:
            instance.stop()
        
        if wait:
            if force:
                waiter = ec2_manager.ec2.meta.client.get_waiter('instance_terminated')
            else:
                waiter = ec2_manager.ec2.meta.client.get_waiter('instance_stopped')
            waiter.wait(InstanceIds=[instance.id])
        
        instance.reload()
        
        return {
            'success': True,
            'instance_id': instance.id,
            'instance_name': next((tag['Value'] for tag in instance.tags if tag['Key'] == 'Name'), None),
            'state': instance.state['Name'],
            'message': f"Stopped instance {instance.id}"
        }
        
    except Exception as e:
        raise Exception(f"Failed to stop instance: {e}")


def list_instances(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    List EC2 instances
    Args: { state, tags }
    """
    state_filter = args.get('state')  # running, stopped, etc
    tag_filters = args.get('tags', {})
    
    try:
        instances_list = ec2_manager.ec2.instances.all()
        
        if state_filter:
            instances_list = instances_list.filter(
                Filters=[{'Name': 'instance-state-name', 'Values': [state_filter]}]
            )
        
        if tag_filters:
            filters = [
                {'Name': f'tag:{key}', 'Values': [value]}
                for key, value in tag_filters.items()
            ]
            instances_list = instances_list.filter(Filters=filters)
        
        instances = list(instances_list)
        
        return {
            'success': True,
            'count': len(instances),
            'instances': [
                {
                    'instance_id': i.id,
                    'instance_type': i.instance_type,
                    'state': i.state['Name'],
                    'public_ip': i.public_ip_address,
                    'private_ip': i.private_ip_address,
                    'name': next((tag['Value'] for tag in i.tags if tag['Key'] == 'Name'), None) if i.tags else None,
                    'launch_time': str(i.launch_time),
                    'ami_id': i.image_id
                }
                for i in instances
            ]
        }
        
    except Exception as e:
        raise Exception(f"Failed to list instances: {e}")


def create_instance(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create new EC2 instance
    Args: { image_id, instance_type, name, key_name, security_group, count }
    """
    image_id = args.get('image_id')
    instance_type = args.get('instance_type', 't2.micro')
    name = args.get('name')
    key_name = args.get('key_name')
    security_group = args.get('security_group', 'default')
    count = args.get('count', 1)
    
    if not image_id:
        raise ValueError("image_id is required")
    
    try:
        instances = ec2_manager.ec2.create_instances(
            ImageId=image_id,
            MinCount=count,
            MaxCount=count,
            InstanceType=instance_type,
            KeyName=key_name,
            SecurityGroups=[security_group]
        )
        
        # Tag instances with name
        if name:
            for instance in instances:
                instance.create_tags(Tags=[{'Key': 'Name', 'Value': f'{name}-{instances.index(instance)}'}])
        
        return {
            'success': True,
            'instance_ids': [i.id for i in instances],
            'instance_count': len(instances),
            'instance_type': instance_type,
            'image_id': image_id,
            'message': f"Created {len(instances)} instance(s)"
        }
        
    except Exception as e:
        raise Exception(f"Failed to create instances: {e}")


def get_instance_details(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get detailed information about instance
    Args: { instance_id }
    """
    instance_id = args.get('instance_id')
    
    if not instance_id:
        raise ValueError("instance_id is required")
    
    try:
        instance = ec2_manager.get_instance_by_id_or_tag(instance_id)
        
        return {
            'success': True,
            'instance_id': instance.id,
            'instance_type': instance.instance_type,
            'state': instance.state['Name'],
            'ami_id': instance.image_id,
            'public_ip': instance.public_ip_address,
            'private_ip': instance.private_ip_address,
            'vpc_id': instance.vpc_id,
            'subnet_id': instance.subnet_id,
            'security_groups': [sg['GroupId'] for sg in instance.security_groups],
            'key_name': instance.key_name,
            'launch_time': str(instance.launch_time),
            'tags': {tag['Key']: tag['Value'] for tag in instance.tags} if instance.tags else {}
        }
        
    except Exception as e:
        raise Exception(f"Failed to get instance details: {e}")
