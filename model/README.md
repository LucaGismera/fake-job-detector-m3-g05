The fine-tuned model (output of training/train.py, trained on Kaggle on 14/12/2026).

- config.json, model.safetensors (~500 MB, stored with Git LFS): the RoBERTa-base weights after fine-tuning
- tokenizer.json, tokenizer_config.json: the tokenizer
- inference_config.json: decision threshold, max length, hyperparameters and test metrics (read by the app)
- metrics.json: validation and test results of this model

This folder is copied into the Docker image by the Dockerfile.
