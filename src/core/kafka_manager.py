"""
Kafka Communication Manager for Azure Cloud Management System
Handles all inter-agent communication via Apache Kafka
"""

import json
import logging
import asyncio
import time
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
import uuid
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError
import threading
from concurrent.futures import ThreadPoolExecutor
from src.config.basic_config import get_config

logger = logging.getLogger(__name__)

@dataclass
class Message:
    """Standard message format for agent communication"""
    id: str
    timestamp: str
    sender_agent: str
    receiver_agent: str
    message_type: str
    payload: Dict[str, Any]
    correlation_id: Optional[str] = None
    
    @classmethod
    def create(cls, sender: str, receiver: str, msg_type: str, 
               payload: Dict[str, Any], correlation_id: Optional[str] = None) -> 'Message':
        """Create a new message with auto-generated ID and timestamp"""
        return cls(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_agent=sender,
            receiver_agent=receiver,
            message_type=msg_type,
            payload=payload,
            correlation_id=correlation_id
        )
    
    def to_json(self) -> str:
        """Convert message to JSON string"""
        return json.dumps(asdict(self))
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Message':
        """Create message from JSON string"""
        data = json.loads(json_str)
        return cls(**data)

class KafkaManager:
    """
    Kafka communication manager for agent message passing
    """
    
    def __init__(self):
        self.config = get_config()
        self.producer: Optional[KafkaProducer] = None
        self.consumers: Dict[str, KafkaConsumer] = {}
        self.message_handlers: Dict[str, Callable] = {}
        self.running = False
        self.consumer_threads: List[threading.Thread] = []
        self.executor = ThreadPoolExecutor(max_workers=4)
        
    def initialize_producer(self) -> bool:
        """Initialize Kafka producer"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.config.kafka.bootstrap_servers.split(','),
                value_serializer=lambda v: v.encode('utf-8'),
                key_serializer=lambda v: v.encode('utf-8') if v else None,
                acks='all',  # Wait for all replicas to acknowledge
                retries=3,
                retry_backoff_ms=1000,
                request_timeout_ms=30000
            )
            logger.info("Kafka producer initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Kafka producer: {e}")
            return False
    
    def initialize_consumer(self, group_id: str, topics: List[str]) -> bool:
        """Initialize Kafka consumer for specific topics"""
        try:
            consumer = KafkaConsumer(
                *topics,
                bootstrap_servers=self.config.kafka.bootstrap_servers.split(','),
                group_id=group_id,
                auto_offset_reset='latest',
                enable_auto_commit=True,
                auto_commit_interval_ms=1000,
                value_deserializer=lambda m: m.decode('utf-8'),
                key_deserializer=lambda m: m.decode('utf-8') if m else None,
                consumer_timeout_ms=5000  # 5 second timeout for polling
            )
            
            self.consumers[group_id] = consumer
            logger.info(f"Kafka consumer initialized for group {group_id}, topics: {topics}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Kafka consumer for group {group_id}: {e}")
            return False
    
    def send_message(self, topic: str, message: Message, key: Optional[str] = None) -> bool:
        """
        Send message to Kafka topic
        
        Args:
            topic: Kafka topic name
            message: Message object to send
            key: Optional partition key
            
        Returns:
            True if message sent successfully
        """
        if not self.producer:
            logger.error("Kafka producer not initialized")
            return False
        
        try:
            # Use receiver agent as key for consistent partitioning
            partition_key = key or message.receiver_agent
            
            future = self.producer.send(
                topic, 
                value=message.to_json(),
                key=partition_key
            )
            
            # Wait for message to be sent (synchronous)
            record_metadata = future.get(timeout=10)
            
            logger.debug(f"Message sent to {topic} (partition {record_metadata.partition}, offset {record_metadata.offset})")
            return True
            
        except KafkaError as e:
            logger.error(f"Failed to send message to {topic}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending message to {topic}: {e}")
            return False
    
    def register_message_handler(self, message_type: str, handler: Callable[[Message], None]):
        """Register handler for specific message type"""
        self.message_handlers[message_type] = handler
        logger.info(f"Registered handler for message type: {message_type}")
    
    def start_consuming(self, group_id: str):
        """Start consuming messages for a specific consumer group"""
        if group_id not in self.consumers:
            logger.error(f"No consumer initialized for group {group_id}")
            return
        
        consumer = self.consumers[group_id]
        
        def consume_messages():
            """Consumer thread function"""
            logger.info(f"Started consuming messages for group {group_id}")
            
            while self.running:
                try:
                    message_batch = consumer.poll(timeout_ms=1000)
                    
                    for topic_partition, messages in message_batch.items():
                        for kafka_message in messages:
                            try:
                                # Parse message
                                message = Message.from_json(kafka_message.value)
                                
                                # Handle message asynchronously
                                self.executor.submit(self._handle_message, message)
                                
                            except Exception as e:
                                logger.error(f"Error processing message from {topic_partition}: {e}")
                
                except Exception as e:
                    logger.error(f"Error in consumer loop for group {group_id}: {e}")
                    if self.running:
                        time.sleep(5)  # Wait before retrying
        
        # Start consumer thread
        thread = threading.Thread(target=consume_messages, daemon=True)
        thread.start()
        self.consumer_threads.append(thread)
        self.running = True
    
    def _handle_message(self, message: Message):
        """Handle received message by calling appropriate handler"""
        try:
            handler = self.message_handlers.get(message.message_type)
            if handler:
                handler(message)
            else:
                logger.warning(f"No handler registered for message type: {message.message_type}")
        except Exception as e:
            logger.error(f"Error handling message {message.id}: {e}")
    
    def stop(self):
        """Stop all consumers and close connections"""
        logger.info("Stopping Kafka manager...")
        self.running = False
        
        # Wait for consumer threads to finish
        for thread in self.consumer_threads:
            thread.join(timeout=5)
        
        # Close consumers
        for group_id, consumer in self.consumers.items():
            try:
                consumer.close()
                logger.info(f"Closed consumer for group {group_id}")
            except Exception as e:
                logger.error(f"Error closing consumer for group {group_id}: {e}")
        
        # Close producer
        if self.producer:
            try:
                self.producer.close()
                logger.info("Closed Kafka producer")
            except Exception as e:
                logger.error(f"Error closing Kafka producer: {e}")
        
        # Shutdown executor
        self.executor.shutdown(wait=True)
        
        logger.info("Kafka manager stopped")

class AgentKafkaInterface:
    """
    High-level interface for agents to communicate via Kafka
    """
    
    def __init__(self, agent_name: str, kafka_manager: KafkaManager):
        self.agent_name = agent_name
        self.kafka_manager = kafka_manager
        self.config = get_config()
    
    def send_metrics(self, metrics: Dict[str, Any], vm_name: str) -> bool:
        """Send metrics to the metrics topic"""
        message = Message.create(
            sender=self.agent_name,
            receiver="decision_agent",
            msg_type="metrics_data",
            payload={
                "vm_name": vm_name,
                "metrics": metrics,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
        return self.kafka_manager.send_message(
            topic=self.config.kafka.topic_metrics,
            message=message,
            key=vm_name
        )
    
    def send_decision(self, vm_name: str, decision: str, reasoning: str) -> bool:
        """Send scaling decision to the decisions topic"""
        message = Message.create(
            sender=self.agent_name,
            receiver="executor_agent",
            msg_type="scaling_decision",
            payload={
                "vm_name": vm_name,
                "decision": decision,
                "reasoning": reasoning,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
        return self.kafka_manager.send_message(
            topic=self.config.kafka.topic_decisions,
            message=message,
            key=vm_name
        )
    
    def send_prediction(self, vm_name: str, predictions: Dict[str, Any]) -> bool:
        """Send resource predictions to the predictions topic"""
        message = Message.create(
            sender=self.agent_name,
            receiver="decision_agent",
            msg_type="resource_prediction",
            payload={
                "vm_name": vm_name,
                "predictions": predictions,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
        return self.kafka_manager.send_message(
            topic=self.config.kafka.topic_predictions,
            message=message,
            key=vm_name
        )
    
    def send_action_result(self, vm_name: str, action: str, success: bool, details: str) -> bool:
        """Send action execution result to the actions topic"""
        message = Message.create(
            sender=self.agent_name,
            receiver="monitoring_agent",
            msg_type="action_result",
            payload={
                "vm_name": vm_name,
                "action": action,
                "success": success,
                "details": details,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
        return self.kafka_manager.send_message(
            topic=self.config.kafka.topic_actions,
            message=message,
            key=vm_name
        )

# Global Kafka manager instance
kafka_manager: Optional[KafkaManager] = None

def get_kafka_manager() -> KafkaManager:
    """Get global Kafka manager instance"""
    global kafka_manager
    if kafka_manager is None:
        kafka_manager = KafkaManager()
    return kafka_manager

def initialize_kafka() -> bool:
    """Initialize Kafka manager with producer and consumers"""
    manager = get_kafka_manager()
    
    # Initialize producer
    if not manager.initialize_producer():
        return False
    
    logger.info("Kafka communication system initialized successfully")
    return True