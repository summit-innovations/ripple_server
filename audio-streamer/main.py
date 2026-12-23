"""
audio-streamer: receives audio blocks over a WebSocket, processes them
(processing.py), and sends the processed blocks back on the same socket.

Packet format, both directions (one WebSocket binary message per block):
    bytes 0-3   uint32 little-endian  sequence number
    bytes 4-5   uint16 little-endian  number of channels
    bytes 6-7   uint16 little-endian  frames per channel in this block
    bytes 8-    int16 little-endian   PCM, interleaved: L0 R0 L1 R1 ...

Run:  uvicorn main:app --host 127.0.0.1 --port 8001   (prod; dev uses 8081)
Deps: pip install "uvicorn[standard]" fastapi numpy
"""
import os
import struct

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from processing import Processor

API_KEY = os.environ["UPLOAD_API_KEY"]
# Change this so that the sample rate is received from the client somehow. I don't like this setting
SAMPLE_RATE = int(os.getenv("STREAM_SAMPLE_RATE", "16000"))

HEADER = struct.Struct("<IHH")  # seq, n_channels, n_frames
MAX_CHANNELS = 8
MAX_FRAMES = 1024

app = FastAPI()

# This is a test for the stream
@app.websocket("/stream/echo")
async def echo_ws(websocket: WebSocket):
    if websocket.headers.get("x-api-key") != API_KEY:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        while True:
            text = await websocket.receive_text()
            await websocket.send_text(f"server got: {text}")
    except WebSocketDisconnect:
        pass

@app.websocket("/stream/process")
async def stream_ws(websocket: WebSocket):
    # HTTPException doesn't work for WebSockets; reject by closing before accepting.
    if websocket.headers.get("x-api-key") != API_KEY:
        await websocket.close(code=1008)
        return
    await websocket.accept()

    processor = None
    try:
        while True:
            msg = await websocket.receive_bytes()
            if len(msg) < HEADER.size:
                continue
            seq, channels, frames = HEADER.unpack_from(msg)
            if not (1 <= channels <= MAX_CHANNELS and 1 <= frames <= MAX_FRAMES) \
                    or len(msg) != HEADER.size + channels * frames * 2:
                continue  # malformed packet: ignore it

            pcm = np.frombuffer(msg, dtype="<i2", offset=HEADER.size,
                                count=channels * frames).reshape(frames, channels)

            if processor is None:  # first packet of this connection
                processor = Processor(channels, SAMPLE_RATE)

            out = processor.process(pcm.astype(np.float32) / 32768.0)
            out16 = np.clip(out * 32768.0, -32768, 32767).astype("<i2")

            await websocket.send_bytes(HEADER.pack(seq, out16.shape[1], out16.shape[0])
                                       + out16.tobytes())
    except WebSocketDisconnect:
        pass
