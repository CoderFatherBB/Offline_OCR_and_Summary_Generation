# Flask app

Follow the [root quickstart](../README.md#try-it-locally) for the dependency setup, model download, synthetic demo, and test command.

- `app.py`: local Flask server with document extraction and summarization endpoints.
- `prefetch_models.py`: one-time download of the FLAN-T5 Small tokenizer and model.
- `templates/index.html`, `static/styles.css`, and `static/script.js`: UI, served without CDN dependencies.
- `test_app.py`: extraction, validation, and UI smoke tests.
