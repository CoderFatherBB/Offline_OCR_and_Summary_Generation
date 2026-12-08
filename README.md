# Offline OCR & Summarization

A local Flask app that turns documents into editable text and generates a summary. Upload an image or digital document, correct the extracted text, then summarize it without sending the document to a hosted OCR or language-model API.

Built by **Team Sonic Coder** for the L&T NEUROHACK Silver problem statement.

## Demo

![The running Flask app displays text extracted from a synthetic library notice](docs/demo-app.png)

Captured from the local app after running Tesseract on the [synthetic input image](docs/demo-notice.png). The screenshot shows the extraction and review stage, before summary generation.

## Try it locally

You’ll need Python 3.13 and Tesseract with the English (`eng`) language data. On macOS, install Tesseract with Homebrew if it isn't already installed:

```bash
brew install tesseract
tesseract --list-langs
```

On Linux, install the equivalent Tesseract and English language packages for your distribution. Check that the language list includes `eng`.

```bash
git clone https://github.com/CoderFatherBB/Offline_OCR_and_Summary_Generation.git
cd Offline_OCR_and_Summary_Generation
python3.13 -m venv .venv
source .venv/bin/activate
export HF_HOME="$PWD/.cache/huggingface"
python -m pip install -r "Flask App/requirements.txt"

# Download these once while online, in the same environment used to run the app.
python -m spacy download en_core_web_sm
python "Flask App/prefetch_models.py"

python "Flask App/app.py"
```

Open **http://127.0.0.1:5000**, upload the [synthetic reading-room notice](docs/demo-notice.png), review the OCR text, and select **Generate summary**. The one-time FLAN-T5 weights download is about 308 MB. If you use the project cache above, set the same HF_HOME when starting the app in a new shell. The first summary can be slower than later requests. The app uses cached model files at runtime and its browser assets are served locally. Keep the Flask process running when using the app offline.

To try OCR only, install Flask, Pillow and pytesseract in the virtual environment instead of the full requirements and skip the model downloads.

Run the smoke tests from the repo root: `python -m unittest discover -s "Flask App" -p "test_*.py"`.

## How it works

| Stage | Runtime |
| --- | --- |
| Extract | Tesseract for PNG, JPEG and GIF images; PyMuPDF for PDF text layers; python-docx, pandas/openpyxl, and Python parsers for digital documents |
| Review | Edit the extracted text in the browser and optionally add context |
| Summarize | spaCy checks text structure; [FLAN-T5 Small](https://huggingface.co/google/flan-t5-small) runs locally through Transformers and PyTorch |

The separate handwritten and digital OCR training notebooks are experiments, not the models wired into the Flask app.

## Current limits

- Text-layer PDFs only. For a scanned PDF, convert the pages to images first.
- OCR is configured for English. Results depend on image quality; handwritten and multi-column text should be checked manually.
- The summarizer truncates long inputs at 512 tokens, including its instruction and any context. Generated summaries can omit or misstate details.
- The upload request limit is 16 MiB. This is a local development prototype, not a public upload service.

## Project files

- [Flask app](Flask%20App/) — runtime, templates and tests.
- [Handwriting experiments](Handwritten%20Text%20Extraction%20Model/) · [digital OCR experiments](Digital%20Font%20Text%20Extractiion%20Model/) · [summarization notebook](Summary%20Generator%20NLP%20Model/) — separate research artifacts.

**Team Sonic Coder:** Aditya Chavan, [Bhavin Baldota](https://www.linkedin.com/in/bhavin-baldota-103553234/), Saumya Shah, and Sharvari Korde.

[MIT License](LICENSE)
