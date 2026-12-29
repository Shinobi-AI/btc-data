# 29.12.2026 · перевод апскейлера Real-ESRGAN (realesr-general-x4v3, BSD-3) в ONNX — чтобы увеличивать кадры ролика
# без torch (Shinobi_Di: «нужно повысить качество, при зуме расплывается самурай и робот»). Кадры ролика сюда не попадают.
import torch, torch.nn as nn, torch.nn.functional as F, urllib.request, os
class SRVGGNetCompact(nn.Module):
    def __init__(s, num_feat=64, num_conv=32, upscale=4):
        super().__init__(); s.upscale = upscale; s.body = nn.ModuleList([nn.Conv2d(3, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)])
        for _ in range(num_conv): s.body += [nn.Conv2d(num_feat, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)]
        s.body.append(nn.Conv2d(num_feat, 3 * upscale * upscale, 3, 1, 1)); s.up = nn.PixelShuffle(upscale)
    def forward(s, x):
        out = x
        for m in s.body: out = m(out)
        return s.up(out) + F.interpolate(x, scale_factor=s.upscale, mode='nearest')
os.makedirs('sr', exist_ok=True)
for name, url, nc in (('realesr-general-x4v3', 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth', 32),
                      ('realesr-animevideov3', 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth', 16)):
    p = f'sr/{name}.pth'; urllib.request.urlretrieve(url, p)
    sd = torch.load(p, map_location='cpu'); sd = sd.get('params_ema', sd.get('params', sd))
    m = SRVGGNetCompact(num_conv=nc); m.load_state_dict(sd, strict=True); m.eval()
    x = torch.rand(1, 3, 64, 64)
    torch.onnx.export(m, x, f'sr/{name}.onnx', input_names=['x'], output_names=['y'], opset_version=17,
                      dynamic_axes={'x': {2: 'h', 3: 'w'}, 'y': {2: 'H', 3: 'W'}}, dynamo=False)
    os.remove(p); print(name, 'готово', os.path.getsize(f'sr/{name}.onnx') // 1024, 'КБ')
