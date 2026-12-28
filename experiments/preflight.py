"""Read-only server readiness check; never installs/downloads packages."""
import argparse,importlib.util,json,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--load-model',action='store_true');p.add_argument('--device',default='auto');a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    modules=['numpy','pandas','PIL','sklearn','cv2','torch','torchvision','pytorch_wavelets','pywt','streamlit','matplotlib']
    missing=[m for m in modules if importlib.util.find_spec(m) is None]
    print('Python:',sys.version);print('Missing modules:',missing or 'none')
    for name in ['encoder_final.pth','denoiser_final.pth','model_sigma200.pth']:
        path=root/'CAMPrints/camprints_sys/saved_models'/name
        print('Checkpoint:',name,'OK' if path.exists() else 'MISSING')
        if not path.exists():missing.append(name)
    if missing:
        print('Install dependencies in the SERVER reproduction environment; see experiments/README.md.')
        raise SystemExit(1)
    import torch,torchvision
    print('torch:',torch.__version__,'torchvision:',torchvision.__version__,'CUDA available:',torch.cuda.is_available())
    if a.load_model:
        from .engine import Engine
        engine=Engine(a.device,batch_size=1)
        print('All checkpoint state dictionaries loaded; signature:',engine.signature)
    print('Preflight passed. Run the smoke experiment before full evaluation.')
if __name__=='__main__':main()
