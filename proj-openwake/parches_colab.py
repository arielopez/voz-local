import subprocess
subprocess.run(["pip", "install", "espeak-phonemizer", "onnxscript", "onnx"])
subprocess.run(["apt-get", "install", "-y", "espeak-ng"], capture_output=True)
