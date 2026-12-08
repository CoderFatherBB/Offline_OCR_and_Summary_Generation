"""Download the summarizer once; the web app never downloads model files."""

from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from app import MODEL_NAME


if __name__ == "__main__":
    AutoTokenizer.from_pretrained(MODEL_NAME, token=False)
    AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME, token=False, use_safetensors=True)
