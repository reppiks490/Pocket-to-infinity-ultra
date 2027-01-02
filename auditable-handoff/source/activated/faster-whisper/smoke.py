# Import-only qualification: NO weights download, NO WhisperModel instantiation.
import importlib.metadata as md, inspect
import faster_whisper
from faster_whisper import WhisperModel, BatchedInferencePipeline
from faster_whisper.vad import VadOptions
sig = inspect.signature(WhisperModel.__init__)
assert "model_size_or_path" in sig.parameters, sig
assert "device" in sig.parameters, sig
vad = VadOptions()
print("PASS faster-whisper", md.version("faster-whisper"),
      "WhisperModel params", list(sig.parameters)[:8],
      "VadOptions", vad, "BatchedInferencePipeline", BatchedInferencePipeline.__name__,
      "import-only no-weights")
