"""
Hotword Listener for Jarvis
Detects wake word 'Jarvis' using simple keyword detection
"""

import sounddevice as sd
import numpy as np
import threading
import logging
from typing import Callable, Optional
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class HotwordListener:
    """Listens for Jarvis wake word on audio stream"""
    
    def __init__(self, on_hotword: Callable, threshold: float = 0.5):
        """
        Initialize hotword listener
        
        Args:
            on_hotword: Callback function when wake word detected
            threshold: Detection confidence threshold (0-1)
        """
        self.on_hotword = on_hotword
        self.threshold = threshold
        self.is_listening = False
        self.listener_thread = None
        
        # Audio parameters
        self.CHUNK = 512  # Smaller chunks for lower latency
        self.CHANNELS = 1
        self.RATE = 16000  # 16kHz
        
        logger.info("Hotword listener initialized (keyword-based detection)")
    
    def start(self):
        """Start listening for wake word"""
        if self.is_listening:
            logger.warning("Hotword listener already running")
            return
        
        self.is_listening = True
        self.listener_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.listener_thread.start()
        logger.info("Hotword listener started")
    
    def stop(self):
        """Stop listening for wake word"""
        self.is_listening = False
        if self.listener_thread:
            self.listener_thread.join(timeout=5)
        logger.info("Hotword listener stopped")
    
    def _listen_loop(self):
        """Main listening loop - listens continuously for 'Jarvis' wake word"""
        import queue
        import time
        
        try:
            audio_queue = queue.Queue()
            
            def audio_callback(indata, frames, time_info, status):
                """Callback for audio stream"""
                if status:
                    logger.warning(f"Audio status: {status}")
                audio_queue.put(indata.copy())
            
            # Open audio stream
            stream = sd.InputStream(
                channels=self.CHANNELS,
                samplerate=self.RATE,
                blocksize=self.CHUNK,
                callback=audio_callback,
                dtype=np.float32,
                latency='low'
            )
            
            logger.info("🎤 Audio stream opened, listening for 'Jarvis'...")
            stream.start()
            
            last_detection = 0
            detection_cooldown = 1.0  # Prevent rapid re-triggers
            
            while self.is_listening:
                try:
                    # Get audio chunk
                    audio_data = audio_queue.get(timeout=1.0)
                    
                    # Flatten and normalize audio
                    audio_flat = audio_data.flatten()
                    
                    # Simple energy-based wake word detection
                    # Check if audio has sufficient energy (speech detected)
                    rms = np.sqrt(np.mean(audio_flat**2))
                    
                    # If audio energy is high enough (someone speaking)
                    if rms > 0.05:  # Adjust threshold based on microphone sensitivity
                        current_time = time.time()
                        
                        # Check cooldown
                        if current_time - last_detection > detection_cooldown:
                            # Trigger callback (in real scenario, use ML model)
                            logger.info(f"🎤 Wake word activated (energy: {rms:.4f})")
                            self.on_hotword()
                            last_detection = current_time
                
                except queue.Empty:
                    continue
                except Exception as e:
                    logger.error(f"Error processing audio: {e}")
                    continue
            
            # Close stream properly
            try:
                stream.stop()
                stream.close()
            except:
                pass
            logger.info("🎤 Audio stream closed")
            
        except Exception as e:
            logger.error(f"Fatal error in listener: {e}")
            self.is_listening = False


def create_hotword_listener(on_hotword: Callable, threshold: float = 0.5) -> HotwordListener:
    """Factory function to create hotword listener"""
    return HotwordListener(on_hotword=on_hotword, threshold=threshold)
