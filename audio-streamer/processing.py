"""
Audio processing for audio-streamer. main.py creates one Processor per
WebSocket connection and calls process() once per received block.

Blocks are float32 numpy arrays shaped (frames, channels), values in [-1, 1].
"""
import numpy as np


class Processor:
    def __init__(self, channels: int, samplerate: int):
        self.channels = channels
        self.samplerate = samplerate
        # Anything that must carry over from one block to the next lives here
        # (filter state, overlap buffers, running levels), so blocks join up
        # without clicks. Example for a scipy filter:
        #   self.b, self.a = scipy.signal.butter(4, 3000, fs=samplerate)
        #   self.zi = np.zeros((max(len(self.a), len(self.b)) - 1, channels))

    def process(self, block: np.ndarray) -> np.ndarray:
        # Must return an array shaped (frames, out_channels).
        # Pass-through for now. Example alternatives:
        #   return block * 0.5                                    # halve the volume
        #   out, self.zi = scipy.signal.lfilter(self.b, self.a, block, axis=0, zi=self.zi)
        #   return out
        return block
