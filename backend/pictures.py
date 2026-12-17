"""Search the slide pictures, not only the words printed on them.

Each lecture PDF page is saved as a picture. CLIP turns that picture into
numbers, and turns a question into the same kind of numbers. The closest
picture is the slide the question matches.
"""

import json
from pathlib import Path

import numpy as np

from course.prepare_60001 import lecture_pdf

ROOT = Path(__file__).resolve().parents[1]
IMAGE_ROOT = ROOT / "data" / "processed" / "slides"
CACHE = ROOT / "data" / "processed" / "slide_vectors.npz"
META = ROOT / "data" / "processed" / "slide_vectors.json"
MODEL_NAME = "ViT-B-32"
PRETRAINED = "laion2b_s34b_b79k"


def slide_rows():
    rows = []
    for lecture in range(1, 13):
        pdf = lecture_pdf(lecture)
        if pdf is None:
            continue
        import pypdfium2 as pdfium

        document = pdfium.PdfDocument(str(pdf))
        try:
            for index in range(len(document)):
                number = index + 1
                folder = IMAGE_ROOT / f"lec{lecture:02d}"
                folder.mkdir(parents=True, exist_ok=True)
                path = folder / f"slide{number:03d}.png"
                if not path.exists():
                    page = document[index]
                    bitmap = page.render(scale=1.4)
                    bitmap.to_pil().convert("RGB").save(path)
                    page.close()
                rows.append({"lecture": lecture, "slide": number, "path": str(path)})
        finally:
            document.close()
    return rows


class PictureIndex:
    def __init__(self, rows, matrix, model, tokenizer, device):
        self.rows = rows
        self.matrix = matrix
        self.model = model
        self.tokenizer = tokenizer
        self.device = device

    @classmethod
    def load(cls):
        if not CACHE.exists() or not META.exists():
            return None
        meta = json.loads(META.read_text())
        if meta.get("model") != MODEL_NAME or not meta.get("rows"):
            return None
        import open_clip
        import torch

        device = "mps" if torch.backends.mps.is_available() else "cpu"
        model, _, _ = open_clip.create_model_and_transforms(MODEL_NAME, pretrained=PRETRAINED)
        model = model.to(device).eval()
        tokenizer = open_clip.get_tokenizer(MODEL_NAME)
        matrix = np.load(CACHE)["matrix"]
        return cls(meta["rows"], matrix, model, tokenizer, device)

    def best(self, question):
        import torch

        tokens = self.tokenizer([question]).to(self.device)
        with torch.no_grad():
            feat = self.model.encode_text(tokens).float()
            feat = feat / feat.norm(dim=-1, keepdim=True).clamp_min(1e-6)
            query = feat.squeeze(0).detach().cpu()
        query = torch.nan_to_num(query)
        scores = torch.mv(torch.from_numpy(np.ascontiguousarray(self.matrix)), query).numpy()
        at = int(np.argmax(scores))
        row = self.rows[at]
        return {
            "lecture": row["lecture"],
            "slide": row["slide"],
            "score": round(float(scores[at]), 3),
        }


def build():
    import open_clip
    import torch
    from PIL import Image

    rows = slide_rows()
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model, _, preprocess = open_clip.create_model_and_transforms(MODEL_NAME, pretrained=PRETRAINED)
    model = model.to(device).eval()
    vectors = []
    with torch.no_grad():
        for start in range(0, len(rows), 8):
            batch = rows[start : start + 8]
            images = torch.stack(
                [preprocess(Image.open(row["path"]).convert("RGB")) for row in batch]
            ).to(device)
            feat = model.encode_image(images)
            feat = feat / feat.norm(dim=-1, keepdim=True)
            vectors.append(feat.detach().cpu().numpy().astype(np.float32))
            print(f"encoded {min(start + 8, len(rows))} of {len(rows)}", flush=True)
    matrix = np.vstack(vectors)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez(CACHE, matrix=matrix)
    stored = [{"lecture": row["lecture"], "slide": row["slide"]} for row in rows]
    META.write_text(json.dumps({"model": MODEL_NAME, "pretrained": PRETRAINED, "rows": stored}))
    print(f"saved {len(stored)} pictures on {device}", flush=True)


if __name__ == "__main__":
    build()
