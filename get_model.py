from pathlib import Path
import hashlib, requests
files = {'config.json': 'df34b4f930b23447cd4dc410fabfb42eb3f24e803e6c3f97d618fb359380a36f', 'tokenizer.json': '77a02c8e164413299b4b4c403b14f8e0e1c1b727db4d46a09d6327b861060a34', 'tokenizer_config.json': 'be1cb066d6ef6b074b3f15e6a6dd21ac88ff3cdaedf325f0aaed686c70f75d20', 'onnx/model_quantized.onnx': 'fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478'}
for name,sha in files.items():
    dest=Path('model')/name
    if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest()==sha:continue
    print('Fetching',name,flush=True)
    data=requests.get('https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/'+name,timeout=150)
    data.raise_for_status()
    if hashlib.sha256(data.content).hexdigest()!=sha:raise ValueError('Model file changed. Please check the version.')
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data.content)
