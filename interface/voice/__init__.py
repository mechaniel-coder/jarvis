"""
Voice Interface Orchestrator for Jarvis
Coordinates hotword detection, speech recognition, and text-to-speech
"""

import logging
from typing import Optional, Callable
from pathlib import Path
import threading
import time

from .hotword_listener import HotwordListener, create_hotword_listener
from .stt import SpeechRecognizer, PushToTalkRecognizer, create_speech_recognizer, create_push_to_talk_recognizer
from .tts import JarvisTextToSpeech, create_tts_engine

logger = logging.getLogger(__name__)


class VoiceInterface:
    """Main voice interface coordinating all voice I/O"""
    
    def __init__(
        self, 
        command_callback: Callable,
        use_hotword: bool = True,
        use_push_to_talk: bool = True,
        use_edge_tts: bool = True,
        hotkey: str = 'alt+shift+v'
    ):
        """
        Initialize voice interface
        
        Args:
            command_callback: Function called with transcribed command
            use_hotword: Enable wake word detection
            use_push_to_talk: Enable push-to-talk mode
            use_edge_tts: Use online Edge TTS (better quality) vs offline pyttsx3
            hotkey: Keyboard hotkey for push-to-talk
        """
        self.command_callback = command_callback
        self.use_hotword = use_hotword
        self.use_push_to_talk = use_push_to_talk
        
        self.hotword_listener: Optional[HotwordListener] = None
        self.stt_recognizer: Optional[SpeechRecognizer] = None
        self.tts_engine: Optional[JarvisTextToSpeech] = None
        
        self.is_listening = False
        self.is_initialized = False
        
        self._initialize_components(use_edge_tts, hotkey)
    
    def _initialize_components(self, use_edge_tts: bool, hotkey: str):
        """Initialize all voice components"""
        try:
            # Initialize TTS engine first (most stable)
            logger.info("Initializing TTS engine...")
            self.tts_engine = create_tts_engine(use_edge_tts=use_edge_tts)
            logger.info("✓ TTS engine initialized")
            
            # Initialize STT
            logger.info("Initializing speech recognizer...")
            if self.use_push_to_talk:
                try:
                    self.stt_recognizer = create_push_to_talk_recognizer(
                        on_transcript=self._on_transcript,
                        hotkey=hotkey
                    )
                    logger.info(f"✓ Push-to-talk recognizer initialized (hotkey: {hotkey})")
                except Exception as e:
                    logger.warning(f"Push-to-talk failed, falling back to standard STT: {e}")
                    self.stt_recognizer = create_speech_recognizer(
                        on_transcript=self._on_transcript
                    )
                    logger.info("✓ Speech recognizer initialized")
            else:
                self.stt_recognizer = create_speech_recognizer(
                    on_transcript=self._on_transcript
                )
                logger.info("✓ Speech recognizer initialized")
            
            # Initialize hotword detection if enabled
            if self.use_hotword:
                logger.info("Initializing hotword listener...")
                try:
                    self.hotword_listener = create_hotword_listener(
                        on_hotword=self._on_hotword_detected,
                        threshold=0.5
                    )
                    logger.info("✓ Hotword listener initialized")
                except Exception as e:
                    logger.warning(f"Hotword listener failed: {e}")
                    logger.info("Continuing without wake word detection...")
            
            self.is_initialized = True
            logger.info("All voice components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize voice interface: {e}")
            self.is_initialized = False
            raise
    
    def start(self):
        """Start voice interface"""
        if not self.is_initialized:
            logger.error("Voice interface not initialized")
            return False
        
        try:
            if self.use_hotword and self.hotword_listener:
                self.hotword_listener.start()
            
            self.is_listening = True
            logger.info("Voice interface started")
            
            # Greet user
            self.tts_engine.respond_with_persona('greeting')
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to start voice interface: {e}")
            return False
    
    def stop(self):
        """Stop voice interface"""
        self.is_listening = False
        
        if self.hotword_listener:
            self.hotword_listener.stop()
        
        logger.info("Voice interface stopped")
    
    def _on_hotword_detected(self):
        """Called when wake word is detected"""
        logger.info("Wake word 'Jarvis' detected!")
        
        # Acknowledge wake word
        self.tts_engine.respond_with_persona('awaiting_command')
        
        # Start listening for command
        time.sleep(0.5)
        self._listen_for_command()
    
    def _listen_for_command(self, duration: int = 5):
        """Listen for voice command"""
        try:
            if isinstance(self.stt_recognizer, PushToTalkRecognizer):
                # Push-to-talk handles its own recording
                logger.info("Listening for command...")
            else:
                # Standard STT - use shorter duration for faster response
                logger.info(f"Listening for {duration} seconds...")
                text = self.stt_recognizer.listen_and_transcribe(duration=duration)
        
        except Exception as e:
            logger.error(f"Error listening for command: {e}")
            self.tts_engine.respond_with_persona('error')
    
    def _on_transcript(self, text: str):
        """Called when speech is transcribed"""
        logger.info(f"Received command: {text}")
        
        # Acknowledge
        self.tts_engine.respond_with_persona('thinking')
        
        # Pass to command callback
        if self.command_callback:
            self.command_callback(text)
    
    def speak(self, text: str, wait: bool = False):
        """Speak text"""
        if self.tts_engine:
            self.tts_engine.speak(text, wait=wait)
    
    def speak_with_persona(self, response_type: str, additional_text: str = ""):
        """Speak response with Jarvis persona"""
        if self.tts_engine:
            self.tts_engine.respond_with_persona(response_type, additional_text)


def create_voice_interface(
    command_callback: Callable,
    use_hotword: bool = True,
    use_push_to_talk: bool = True,
    use_edge_tts: bool = True,
    hotkey: str = 'alt+shift+v'
) -> VoiceInterface:
    """Factory function for voice interface"""
    return VoiceInterface(
        command_callback=command_callback,
        use_hotword=use_hotword,
        use_push_to_talk=use_push_to_talk,
        use_edge_tts=use_edge_tts,
        hotkey=hotkey
    )
