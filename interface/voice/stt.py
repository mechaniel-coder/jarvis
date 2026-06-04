"""
Speech-to-Text (STT) for Jarvis
Uses Whisper for high-accuracy speech recognition
Includes Voice Activity Detection (VAD) for natural conversation
"""

import whisper
import sounddevice as sd
import numpy as np
import threading
import logging
from typing import Callable, Optional
from pathlib import Path
import queue

logger = logging.getLogger(__name__)


class SpeechRecognizer:
    """Captures and transcribes speech using Whisper"""
    
    def __init__(self, on_transcript: Callable, language: str = 'en'):
        """
        Initialize speech recognizer
        
        Args:
            on_transcript: Callback when speech is transcribed
            language: Language code ('en', 'es', etc)
        """
        self.on_transcript = on_transcript
        self.language = language
        self.is_recording = False
        self.record_thread = None
        self.audio_queue = queue.Queue()
        
        # Audio parameters for push-to-talk
        self.CHUNK = 1024
        self.CHANNELS = 1
        self.RATE = 16000  # Whisper uses 16kHz
        
        try:
            # Initialize Whisper model
            self.model = whisper.load_model("base")
            logger.info("Loaded Whisper model (base)")
        except Exception as e:
            logger.warning(f"Failed to load model: {e}")
            self.model = None
    
    def record_from_microphone(self, duration: int = 10) -> np.ndarray:
        """
        Record audio from microphone for specified duration
        
        Args:
            duration: Recording duration in seconds
            
        Returns:
            Audio data as numpy array
        """
        try:
            logger.info(f"Recording for {duration} seconds... (Listening)")
            
            # Record using sounddevice
            audio_data = sd.rec(
                int(self.RATE * duration),
                samplerate=self.RATE,
                channels=self.CHANNELS,
                dtype=np.float32
            )
            sd.wait()
            
            logger.info("Recording complete")
            return audio_data
            
        except Exception as e:
            logger.error(f"Failed to record audio: {e}")
            return np.array([])
    
    def transcribe(self, audio_data: np.ndarray) -> str:
        """
        Transcribe audio data using Whisper
        
        Args:
            audio_data: Audio as numpy array
            
        Returns:
            Transcribed text
        """
        try:
            result = self.model.transcribe(
                audio_data,
                language=self.language,
                fp16=False  # Use FP32 only (FP16 not supported on CPU)
            )
            
            # Extract text from result
            text = result["text"].strip()
            
            logger.info(f"Transcribed: {text}")
            return text
            
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return ""
    
    def listen_and_transcribe(self, duration: int = 10) -> str:
        """
        Listen for audio with voice activity detection (VAD)
        Stops automatically when silence is detected
        
        Args:
            duration: Maximum listening duration in seconds
            
        Returns:
            Transcribed text
        """
        try:
            logger.info("🎤 Listening (will stop when you pause)...")
            audio_data = self._record_with_vad(max_duration=duration)
            
            if len(audio_data) == 0:
                logger.warning("No audio captured")
                return ""
            
            # Transcribe
            text = self.transcribe(audio_data)
            
            # Call callback
            if self.on_transcript and text:
                self.on_transcript(text)
            
            return text
        
        except Exception as e:
            logger.error(f"Listen error: {e}")
            return ""
    
    def _record_with_vad(self, max_duration: int = 30, silence_threshold: float = 0.02, 
                         silence_duration: float = 1.5) -> np.ndarray:
        """
        Record audio with Voice Activity Detection
        Stops when silence is detected for silence_duration seconds
        
        Args:
            max_duration: Maximum recording time in seconds
            silence_threshold: RMS threshold below which is considered silence
            silence_duration: Duration of silence needed to stop recording (in seconds)
            
        Returns:
            Audio data as numpy array
        """
        try:
            CHUNK = 1024
            RATE = 16000
            CHANNELS = 1
            
            # Calculate frames for silence detection
            frames_per_chunk = CHUNK / RATE  # Duration of one chunk in seconds
            silence_frames = int(silence_duration / frames_per_chunk)
            
            logger.info(f"Recording with VAD (max {max_duration}s, silence threshold {silence_threshold:.3f})...")
            
            # Record stream
            stream = sd.InputStream(
                channels=CHANNELS,
                samplerate=RATE,
                blocksize=CHUNK,
                dtype=np.float32
            )
            
            all_audio = []
            silent_frames = 0
            max_frames = int(max_duration * RATE / CHUNK)
            frame_count = 0
            speech_started = False
            
            stream.start()
            
            while frame_count < max_frames:
                try:
                    # Read chunk
                    data, _ = stream.read(CHUNK, exception_on_overflow=False)
                    frame_count += 1
                    
                    # Flatten
                    audio_chunk = data.flatten()
                    
                    # Calculate RMS energy
                    rms = np.sqrt(np.mean(audio_chunk ** 2))
                    
                    # Check if this is speech or silence
                    if rms > silence_threshold:
                        # Speech detected
                        speech_started = True
                        silent_frames = 0  # Reset silence counter
                        all_audio.append(audio_chunk)
                        logger.debug(f"Speech: {rms:.4f} (above threshold)")
                    else:
                        # Silence detected
                        if speech_started:
                            silent_frames += 1
                            all_audio.append(audio_chunk)
                            logger.debug(f"Silence: {rms:.4f} ({silent_frames}/{silence_frames} frames)")
                            
                            # Check if enough silence to stop
                            if silent_frames >= silence_frames:
                                logger.info(f"🛑 Silence detected, stopping recording after {frame_count * frames_per_chunk:.1f}s")
                                break
                        else:
                            # Haven't started speaking yet, skip
                            logger.debug(f"Waiting for speech... {rms:.4f}")
                    
                except Exception as e:
                    logger.error(f"Error reading audio: {e}")
                    break
            
            stream.stop()
            stream.close()
            
            # Combine all chunks
            if all_audio:
                result = np.concatenate(all_audio)
                logger.info(f"✓ Recorded {len(result) / RATE:.1f} seconds of audio")
                return result
            else:
                logger.warning("No audio recorded")
                return np.array([])
        
        except Exception as e:
            logger.error(f"VAD error: {e}")
            return np.array([])
    
    def start(self):
        """Start continuous listening in background thread"""
        if self.is_recording:
            logger.warning("Already recording")
            return
        
        self.is_recording = True
        self.record_thread = threading.Thread(target=self._continuous_listen, daemon=True)
        self.record_thread.start()
        logger.info("Started continuous listening")
    
    def stop(self):
        """Stop listening"""
        self.is_recording = False
        if self.record_thread:
            self.record_thread.join(timeout=5)
        logger.info("Stopped listening")
    
    def _continuous_listen(self):
        """Continuously listen and transcribe"""
        while self.is_recording:
            try:
                # Record short chunks (3 seconds for faster response)
                audio_data = self.record_from_microphone(duration=3)
                
                if len(audio_data) == 0:
                    continue
                
                # Transcribe
                text = self.transcribe(audio_data)
                
                # Call callback if we got text
                if text and text.strip():
                    if self.on_transcript:
                        self.on_transcript(text)
            
            except Exception as e:
                logger.error(f"Error in continuous listen: {e}")
                continue


class PushToTalkRecognizer(SpeechRecognizer):
    """Push-to-talk speech recognition triggered by keyboard"""
    
    def __init__(self, on_transcript: Callable, hotkey: str = 'alt+shift+v'):
        """
        Initialize push-to-talk recognizer
        
        Args:
            on_transcript: Callback when speech is transcribed
            hotkey: Keyboard hotkey to trigger recording
        """
        super().__init__(on_transcript)
        self.hotkey = hotkey
        self.is_armed = False
        
        try:
            import keyboard
            self.keyboard = keyboard
            keyboard.add_hotkey(hotkey, self._on_hotkey_press)
            logger.info(f"Push-to-talk armed with hotkey: {hotkey}")
        except Exception as e:
            logger.error(f"Failed to register hotkey: {e}")
            raise
    
    def _on_hotkey_press(self):
        """Called when hotkey is pressed"""
        if not self.is_armed:
            self.is_armed = True
            logger.info("Push-to-talk: Recording...")
            
            # Record and transcribe in background thread
            thread = threading.Thread(target=self._record_and_transcribe)
            thread.daemon = True
            thread.start()
    
    def _record_and_transcribe(self):
        """Record and transcribe audio"""
        try:
            # Record until user releases key or timeout
            audio_data = self.record_from_microphone(duration=15)
            
            # Transcribe
            text = self.transcribe(audio_data)
            
            # Callback
            if self.on_transcript and text:
                self.on_transcript(text)
        
        finally:
            self.is_armed = False


def create_speech_recognizer(on_transcript: Callable, language: str = 'en') -> SpeechRecognizer:
    """Factory function for speech recognizer"""
    return SpeechRecognizer(on_transcript=on_transcript, language=language)


def create_push_to_talk_recognizer(on_transcript: Callable, hotkey: str = 'alt+shift+v') -> PushToTalkRecognizer:
    """Factory function for push-to-talk recognizer"""
    return PushToTalkRecognizer(on_transcript=on_transcript, hotkey=hotkey)
