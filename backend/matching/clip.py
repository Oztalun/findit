"""CLIP ViT-B/32 image encoder. The weights are downloaded on first use."""

import torch
from transformers import CLIPImageProcessor, CLIPVisionModelWithProjection

MODEL_NAME = "openai/clip-vit-base-patch32"


class ClipEmbedder:
    def __init__(self):
        self.processor = CLIPImageProcessor.from_pretrained(MODEL_NAME)
        self.model = CLIPVisionModelWithProjection.from_pretrained(MODEL_NAME).eval()

    def embed(self, image):
        inputs = self.processor(images=image, return_tensors="pt")
        with torch.inference_mode():
            return self.model(**inputs).image_embeds[0].numpy()
