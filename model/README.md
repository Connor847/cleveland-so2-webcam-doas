# Fine-tuned VIGIA-PlumeNet weights for Cleveland Volcano

`VIGIAPlumeNet_cleveland_finetuned.pth` (89 MB) is attached to the [latest release](https://github.com/Connor847/cleveland-so2-webcam-doas/releases/latest) rather than committed to the repository.

- **Base model:** VIGIA-PlumeNet (Giffard-Roisin et al.), DINOv2 ViT-S/14 with registers and a 6-class segmentation head. The original weights are published under CC0 on [Hugging Face](https://huggingface.co/SophieGif/VIGIA-PlumeNet).
- **Fine-tuning:** further trained on hand-labeled images from the AVERT CLNE visible camera at Cleveland Volcano.
- **Format:** a PyTorch `state_dict` saved from an `nn.DataParallel`-wrapped `DINO2SEG_small_reg` model, so the keys start with `module.`. This is not a traced (TorchScript) file.
- **Classes:** eruption column, ash emission, non-ash emission, lava, land, background/sky.

<!-- TODO: training details (number of labeled Cleveland images, epochs, learning rate) and evaluation metrics. -->

## Running the model

The architecture code lives in the original VIGIA-PlumeNet repository. Its `evaluation.py` loads this kind of file directly:

```bash
git clone https://gricad-gitlab.univ-grenoble-alpes.fr/giffards/vigia-plumenet.git
cd vigia-plumenet
conda create --name VIGIAPlumeNet python=3.11
conda activate VIGIAPlumeNet
pip install -r requirements.txt

# download VIGIAPlumeNet_cleveland_finetuned.pth from the release into trained_models/
python evaluation.py \
   --device cpu \
   --root_test ./data_examples/ \
   --saving_path ./data_examples/results/ \
   --model_path ./trained_models/VIGIAPlumeNet_cleveland_finetuned.pth
```

The first run downloads the DINOv2 backbone through `torch.hub`. Use `--device cuda` on a GPU.

To load the weights in your own code:

```python
import torch
import torch.nn as nn
from models.VIGIAPlumeNet import DINO2SEG_small_reg   # from the vigia-plumenet repo

model = nn.DataParallel(DINO2SEG_small_reg(6))
model.load_state_dict(torch.load('trained_models/VIGIAPlumeNet_cleveland_finetuned.pth', map_location='cpu'))
model.eval()
```
