"""Slide-image embeddings.

Text and images share one space so a question can retrieve a page even when
the wording is thin. The encoder is CLIP ViT-B/32, the model family named
in the proposal (CLIP / SigLIP). Vectors for the twelve slides are cached.
"""

import json
from pathlib import Path

import numpy as np

CACHE = Path(__file__).resolve().parent / "data" / "slide_vectors.npz"
META = Path(__file__).resolve().parent / "data" / "slide_vectors.json"
MODEL_NAME = "ViT-B-32"
PRETRAINED = "laion2b_s34b_b79k"


class ImageIndex:
    def __init__(self, numbers, matrix, model, tokenizer):
        self.numbers = list(numbers)
        self.matrix = matrix
        self.model = model
        self.tokenizer = tokenizer
        self.name = f"CLIP {MODEL_NAME}"

    @classmethod
    def build(cls, slides):
        import open_clip
        import torch
        from PIL import Image

        model, _, preprocess = open_clip.create_model_and_transforms(MODEL_NAME, pretrained=PRETRAINED)
        tokenizer = open_clip.get_tokenizer(MODEL_NAME)
        model.eval()
        numbers = []
        vectors = []
        with torch.no_grad():
            for slide in slides:
                image = preprocess(Image.open(slide["image_path"]).convert("RGB")).unsqueeze(0)
                feat = model.encode_image(image)
                feat = feat / feat.norm(dim=-1, keepdim=True)
                numbers.append(slide["number"])
                vectors.append(feat.squeeze(0).cpu().numpy().astype(np.float32))
        matrix = np.vstack(vectors)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        np.savez(CACHE, matrix=matrix)
        META.write_text(json.dumps({"numbers": numbers, "model": MODEL_NAME, "pretrained": PRETRAINED}))
        return cls(numbers, matrix, model, tokenizer)

    @classmethod
    def load(cls, slides):
        expected = [slide["number"] for slide in slides]
        if CACHE.exists() and META.exists():
            meta = json.loads(META.read_text())
            if meta.get("numbers") == expected and meta.get("model") == MODEL_NAME:
                import open_clip

                model, _, _ = open_clip.create_model_and_transforms(MODEL_NAME, pretrained=PRETRAINED)
                tokenizer = open_clip.get_tokenizer(MODEL_NAME)
                model.eval()
                matrix = np.load(CACHE)["matrix"]
                return cls(expected, matrix, model, tokenizer)
        return cls.build(slides)

    def rank(self, question):
        import torch

        tokens = self.tokenizer([question])
        with torch.no_grad():
            feat = self.model.encode_text(tokens)
            feat = feat / feat.norm(dim=-1, keepdim=True)
            query = feat.squeeze(0).cpu().numpy().astype(np.float32)
        scores = self.matrix @ query
        order = np.argsort(-scores)
        return [(self.numbers[int(i)], float(scores[int(i)])) for i in order]
