"""
edge-tts synthesis wrapper.
synthesize() is blocking and safe to call from a worker thread.
"""
import asyncio
import edge_tts


async def _synth_async(text: str, voice: str, rate: str, out_path: str) -> None:
    comm = edge_tts.Communicate(text, voice, rate=rate)
    await comm.save(out_path)


def synthesize(text: str, voice: str, rate: str, out_path: str) -> None:
    """Generate MP3 at out_path. Creates and closes its own event loop."""
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_synth_async(text, voice, rate, out_path))
    finally:
        loop.close()
