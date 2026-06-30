import os

# Fix torchaudio.set_audio_backend
os.system('sed -i \'s/torchaudio.set_audio_backend("soundfile")/getattr(torchaudio, "set_audio_backend", lambda x: None)("soundfile")/\' /usr/local/lib/python3.12/dist-packages/torch_audiomentations/utils/io.py')

# Fix torchaudio.info
path = "/usr/local/lib/python3.12/dist-packages/torch_audiomentations/utils/io.py"
with open(path) as f:
    code = f.read()
if "soundfile as _sf" not in code:
    shim = '\nimport soundfile as _sf\nif not hasattr(torchaudio, "info"):\n    class _FakeInfo:\n        def __init__(self, p):\n            i = _sf.info(str(p))\n            self.num_frames = i.frames\n            self.sample_rate = i.samplerate\n    torchaudio.info = _FakeInfo\n'
    code = code.replace("import torchaudio\n", "import torchaudio\n" + shim, 1)
    with open(path, 'w') as f:
        f.write(code)

# Fix torch.load weights_only
os.system("sed -i 's/torch.load(model_path)/torch.load(model_path, weights_only=False)/' piper-sample-generator/generate_samples.py")

# Descargar modelo TTS
os.system("mkdir -p piper-sample-generator/models && wget -q -O piper-sample-generator/models/en-us-libritts-high.pt 'https://github.com/rhasspy/piper-sample-generator/releases/download/v1.0.0/en-us-libritts-high.pt'")

print("Parches aplicados!")
