# leafSense: Crop Disease Detector with a Gen AI Layer
 
Upload a tomato leaf photo, get the likely disease, see which area the model used, and read cited advice in Hindi or English.
 
> Status: planned. Nothing below has been measured yet. "LeafSense" is a working name.
 
## Problem
Models trained on clean lab photos often do much worse on real field photos. This project measures that gap and tries to reduce it.
 
## Features
**Version 1**
- Photo upload and basic quality check
- Classes: healthy, early blight, late blight, leaf mould
- Confidence score and a "not sure" response
- Heatmap of the area that influenced the prediction
- Cited advice in Hindi or English
- Bring your own key (BYOK) for the language model
- follow-up questions, vector search, voice output, scan history, more crops, offline use.
 
## Workflow
```mermaid
flowchart TD
  A[User uploads leaf photo] --> B[Frontend on Vercel]
  B --> C[API on Render]
  C --> D{Clear tomato leaf?}
  D -- No --> E[Ask for another photo]
  D -- Yes --> F[Disease classifier]
  F --> G{Confident?}
  G -- No --> H[Say not sure]
  G -- Yes --> I[Heatmap and matching passages]
  I --> J[LLM using the user's key]
  J --> K[Diagnosis, heatmap, advice, sources]
```
 
The classifier makes the diagnosis. The language model only explains it from the retrieved passages. Without a key, the user still gets the diagnosis, heatmap and source passages.
 
## Tech stack
| Part | Choice |
|---|---|
| Frontend | React with Vite, Tailwind CSS, on Vercel |
| Backend | FastAPI, on Render |
| Training | PyTorch, timm, on Colab or Kaggle |
| Model | EfficientNet-B0, compared with MobileNetV3 |
| Inference | ONNX Runtime (lighter than PyTorch on a small server) |
| Heatmap | Class activation map from exported features and classifier weights |
| Retrieval | Passages tagged by disease (version 1); vector search later |
| LLM | User's choice of Gemini, OpenAI or Groq |
 
## Bring your own key
- The user picks a provider and model, then pastes their key.
- The browser keeps the key in memory only; it is gone on refresh.
- It is sent over HTTPS with each request, passes through the backend, and is never stored or logged.
- Never commit keys to the repository.
 
## API
| Endpoint | Input | Output |
|---|---|---|
| `GET /health` | none | service status |
| `POST /predict` | image | disease, confidence, heatmap |
| `POST /explain` | disease, language, provider, model; key in `X-LLM-Key` header | advice and sources |
 
## Data
| Dataset | Use |
|---|---|
| PlantVillage | Training and lab test |
| PlantDoc | Field images |
| Own photos | Final field test |
 
Keep a record in `data/README.md`:
 
| Source | Link | Licence | Class | Train | Validation | Test |
|---|---|---|---|---|---|---|
| to fill | | | | | | |
 
Rules:
- Check that each dataset has enough images for all four classes.
- Keep photos of the same leaf in one split.
- Never train or tune on the final field test set.
- For your own photos, note date, place, phone and who confirmed the label.
 
## Training
1. Clean and split the data.
2. Train a baseline.
3. Add augmentation and fine-tune with some field images.
4. Compare on the lab and field test sets.
5. Export to ONNX and confirm predictions match PyTorch.
 
## Results
| Model | Lab accuracy | Field accuracy | Field macro F1 |
|---|---|---|---|
| Baseline | TBD | TBD | TBD |
| Improved | TBD | TBD | TBD |
 
Also report per-class F1, a confusion matrix, and tests with non-leaf and unknown-disease photos.
 
## Folder structure
```
frontend/    React app
backend/     FastAPI app, model file, passages
training/    notebooks and scripts
data/        data records (images not committed)
tests/
README.md
```
 
## Run locally
These commands work once the code and `requirements.txt` are added.
```bash
# backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
 
# frontend (second terminal)
cd frontend
npm install
npm run dev
```
 
 
## Roadmap
- [ ] Data record and baseline model
- [ ] Field testing and improvement
- [ ] Heatmap and "not sure" response
- [ ] Cited advice with BYOK
- [ ] Deployment and demo video
 
## Limitations
This is a learning project, not a replacement for an agriculture expert. It covers only the listed classes and can be wrong. Confirm with a local agriculture officer or Krishi Vigyan Kendra before spraying anything.
 