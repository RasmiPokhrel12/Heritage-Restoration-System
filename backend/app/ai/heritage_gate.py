from functools import lru_cache

MODEL = "openai/clip-vit-base-patch32"
THRESHOLD = 0.5
HERITAGE = ["an ancient temple", "a pagoda", "a Buddhist stupa",
            "a historic palace or durbar square", "a temple bell", "a prayer wheel",
            "a stone inscription", "a stone or metal statue of a deity",
            "a traditional wood carving", "an old damaged photograph of a temple"]
OTHER = ["a selfie", "a close-up of a face", "a photo of a person", "a person posing outdoors","a portrait of a man sitting"
         "a group of people", "a dog or cat", "a bird or wild animal", "a flower or plant",
         "a lake or river", "a sunset sky", "a mountain landscape", "a modern building",
         "a house", "a city skyline", "a street with traffic", "a room interior",
         "a vehicle", "food or drink", "an electronic device", "furniture",
         "an everyday object", "a screenshot", "a text document", "a chart or graph",
         "a cartoon or illustration", "a logo or poster"]


@lru_cache
def load_gate():
    from transformers import CLIPModel, CLIPProcessor
    return CLIPModel.from_pretrained(MODEL).eval(), CLIPProcessor.from_pretrained(MODEL)


def heritage_score(image) -> float:
    import torch
    model, processor = load_gate()
    inputs = processor(text=HERITAGE + OTHER, images=image,
                       return_tensors="pt", padding=True)
    with torch.inference_mode():
        probs = model(**inputs).logits_per_image.softmax(dim=1)[0]
    return float(probs[:len(HERITAGE)].sum())
