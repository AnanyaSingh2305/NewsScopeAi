<div align="center">

# NewsScope AI

### AI-Powered News Analysis & Omni-Media Intelligence

**Analyze claims · Explore perspectives · Understand news across languages**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?style=for-the-badge&logo=flask)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Transformers-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=for-the-badge&logo=opencv)

![Status](https://img.shields.io/badge/Status-Active%20Development-22C55E?style=flat-square)
![Platform](https://img.shields.io/badge/Tested%20Platform-Windows-0078D4?style=flat-square)

</div>

<img src="https://capsule-render.vercel.app/api?type=rect&color=7DD3FC&height=2&section=header" width="100%" alt="">

## Overview

**NewsScope AI** is a multimodal news analysis platform designed to help users critically evaluate digital information. It combines transformer-based natural language processing, evidence retrieval, computer vision, translation and speech synthesis in a unified web dashboard.

Rather than treating a fake-news classifier as a source of truth, NewsScope AI separates model predictions from evidence-based claim assessments. Users can explore retrieved sources, political framing, concise summaries and accessible multimedia outputs.

The project is an actively developed research and engineering prototype, with a focus on affordable local inference and responsible presentation of AI-generated results.

<img src="https://capsule-render.vercel.app/api?type=rect&color=7DD3FC&height=2" width="100%" alt="">

## Key Features

| Capability | Description |
| :--- | :--- |
| Evidence-based fact-checking | Retrieves Wikipedia evidence, ranks relevant passages and compares claims using natural language inference (NLI). |
| Claim-level verification | Splits text into candidate claims and checks up to five, returning individual assessments and coverage information through the API. |
| Fake-news classification | Produces model-based real/fake predictions and confidence scores, separate from evidence verification. |
| Political bias analysis | Identifies political content and estimates left, right or center framing; supports non-political and uncertain outcomes. |
| Smart summarization | Generates concise summaries and key points using a transformer-based summarizer. |
| Image deepfake screening | Uses face detection and a pretrained image classifier to flag potentially manipulated face images. |
| Multilingual analysis | Detects supported input languages, translates text for analysis and generates summaries in selected output languages. |
| Accessible audio | Converts summaries into speech using gTTS, with optional ElevenLabs integration. |
| AI avatar video | Generates lip-synchronized news narration using a locally configured Wav2Lip pipeline. |
| Multimedia ingestion | Supports text and document extraction, image OCR and a video transcription pathway (video transcription requires further validation). |
| Interactive dashboard | Presents analysis results, visual indicators, source evidence and multimedia controls. |

<img src="https://capsule-render.vercel.app/api?type=rect&color=7DD3FC&height=2" width="100%" alt="">

## System Architecture

```mermaid
flowchart TD
    A[Text / Documents / Images / Video] --> B[Flask API and Input Processing]
    B --> C[Text Extraction and Language Detection]
    B --> D[Face Detection and Image Screening]
    C --> E[English Translation when required]
    E --> F[Fake News Classifier]
    E --> G[Political Bias Classifier]
    E --> H[Evidence Retrieval and Claim Verification]
    E --> I[Text Summarization]
    H --> J[Wikipedia Evidence]
    J --> K[TF-IDF and Semantic Reranking]
    K --> L[NLI Assessment]
    I --> M[Output Translation]
    M --> N[Text-to-Speech]
    N --> O[Optional Wav2Lip Avatar]
    D --> P[Results Dashboard]
    F --> P
    G --> P
    L --> P
    M --> P
    N --> P
    O --> P
```

The main analysis route executes independent NLP tasks concurrently. Avatar generation uses a separate local Python environment and a background job queue so the dashboard can poll for video completion.

<img src="https://capsule-render.vercel.app/api?type=rect&color=7DD3FC&height=2" width="100%" alt="">

## Evidence-Based Verification

The verification pipeline is designed to distinguish linguistic predictions from retrieved evidence.

1. Extract candidate claims from the input text.
2. Retrieve candidate source passages using the Wikipedia API.
3. Rank passages using TF-IDF and a semantic cross-encoder.
4. Compare evidence against each claim using an NLI model.
5. Aggregate evidence into an assessment and return supporting details, source URLs and claim coverage.

| Assessment | Meaning |
| :--- | :--- |
| `SUPPORTED` | Retrieved evidence supports the checked claim(s). |
| `CONTRADICTED` | Retrieved evidence contradicts a checked claim. |
| `MIXED` | Different claims receive supported and contradicted assessments. |
| `CONFLICTING` | Evidence comparisons produce competing assessments. |
| `UNVERIFIED` | Available evidence is insufficient for a conclusive assessment. |

> These labels describe the automated evidence assessment, not independently established truth. The current API checks up to five sentence-derived claims. Claim-level dashboard presentation and evidence aggregation are still being refined.

## AI Models

| Task | Model / Method |
| :--- | :--- |
| Fake-news classification | `hamzab/roberta-fake-news-classification` |
| Political bias and topic classification | `MoritzLaurer/deberta-v3-base-zeroshot-v1.1-all-33` |
| Summarization | `sshleifer/distilbart-cnn-12-6` |
| Semantic evidence ranking | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Natural language inference | `cross-encoder/nli-deberta-v3-base` |
| Image deepfake classification | `dima806/deepfake_vs_real_image_detection` |
| Face detection | OpenCV YuNet |
| Lip synchronization | Wav2Lip |

Pretrained models are used for inference. Model confidence is not a calibrated probability that a news claim is true.

<img src="https://capsule-render.vercel.app/api?type=rect&color=7DD3FC&height=2" width="100%" alt="">

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| Frontend | HTML5, CSS3, JavaScript, Chart.js, GSAP |
| Backend | Python 3.11, Flask, REST APIs |
| Machine learning | PyTorch, Hugging Face Transformers, scikit-learn, NumPy |
| Computer vision | OpenCV, YuNet, Pillow |
| Document processing | PyMuPDF, Tesseract OCR, pytesseract |
| Language processing | langdetect, deep-translator, Google Translate, MyMemory |
| Audio and video | gTTS, optional ElevenLabs, SpeechRecognition, MoviePy, FFmpeg, Wav2Lip |
| Evidence retrieval | Wikipedia API, Requests, TF-IDF, semantic cross-encoders |
| Development | Git, GitHub, VS Code, Python virtual environments |

<img src="https://capsule-render.vercel.app/api?type=rect&color=7DD3FC&height=2" width="100%" alt="">

## Project Structure

```text
NewsScopeAi/
├── app/
│   ├── __init__.py
│   ├── models/
│   │   ├── fake_news_detector.py
│   │   ├── bias_detector.py
│   │   ├── summarizer.py
│   │   ├── fact_checker.py
│   │   ├── deepfake_detector.py
│   │   ├── ml_loaders.py
│   │   ├── face_detection_yunet_2023mar.onnx
│   │   └── YUNET_LICENSE.txt
│   ├── routes/
│   │   ├── analyze.py
│   │   ├── auth.py
│   │   ├── fake_news.py
│   │   ├── bias.py
│   │   ├── summarize.py
│   │   ├── translate.py
│   │   ├── media.py
│   │   ├── video.py
│   │   └── feed.py
│   └── utils/
│       ├── translator.py
│       ├── tts_generator.py
│       ├── video_generator.py
│       └── ...
├── static/
│   ├── default-avatar.png
│   └── style.css
├── templates/
│   └── index.html
├── .env.example
├── .gitignore
├── requirements.txt
├── run.py
└── README.md
```

Local environments, credentials, generated media, databases and external model checkpoints are excluded from version control.

## Getting Started

### Prerequisites

- Python 3.11 (development tested with 3.11.9)
- Git
- Internet access for initial model downloads, evidence retrieval and online translation/speech services
- Sufficient disk space and memory for pretrained models
- Tesseract OCR for image text extraction; FFmpeg for relevant media workflows

### 1. Clone the repository

```bash
git clone https://github.com/AnanyaSingh2305/NewsScopeAi.git
cd NewsScopeAi
```

### 2. Create a virtual environment (Windows PowerShell)

```powershell
py -3.11 -m venv venv311
.\venv311\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Review `.env.example` and set a strong `SECRET_KEY` in `.env`. Optional service credentials should be configured only if those services are needed. Never commit `.env` or API keys. The core NLP inference pipeline does not require paid OpenAI API credits.

### 4. Start the application

```powershell
python run.py
```

Open **http://127.0.0.1:5000/** in your browser. First-time inference may take longer while model weights download and initialize.

### Optional: Avatar video setup

The local avatar pipeline requires additional components that are not bundled with this repository:

- [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) under `external/Wav2Lip/`
- A separate Python environment at `venv_wav2lip/`
- Compatible Wav2Lip and face-detection checkpoints, including the configured `checkpoints/Wav2Lip-SD-GAN.pt` inside the external Wav2Lip directory
- FFmpeg and compatible audio-processing dependencies
- Local compatibility adjustments for the inference script and audio pipeline

The avatar integration was tested in a separately configured Windows CPU environment. A reproducible setup guide and compatibility patches are planned; cloning the repository alone does not enable avatar generation. Review the upstream model's non-commercial usage terms before use.

<img src="https://capsule-render.vercel.app/api?type=rect&color=7DD3FC&height=2" width="100%" alt="">

## Selected API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| POST | `/api/detect-fake` | Classifier prediction and evidence-based verification |
| POST | `/api/summarize` | Text summarization |
| POST | `/api/generate-video` | Submit an avatar generation job |
| GET | `/api/video-status/<job_id>` | Poll avatar job status |
| POST | `/api/text-to-speech` | Generate speech from text |

Example (PowerShell):

```powershell
$result = Invoke-RestMethod `
  -Uri 'http://127.0.0.1:5000/api/detect-fake' `
  -Method Post `
  -ContentType 'application/json' `
  -Body '{"text":"Chandrayaan-3 successfully landed on the Moon on August 23, 2023."}'

$result.fact_check | ConvertTo-Json -Depth 10
```

The returned assessment depends on retrieved evidence and model behavior at the time of the request.

## Development Progress

| Component | Current state |
| :--- | :--- |
| News classification and political bias | Integrated; broader evaluation pending |
| Claim-level verification | Backend integrated; relevance and aggregation refinements ongoing |
| Summarization | Integrated and locally tested |
| Multilingual text and audio | Locally tested on selected languages, including Hindi and Kannada |
| Image deepfake screening | Integrated; preliminary sample testing completed |
| AI avatar generation | Locally demonstrated on selected languages; additional setup required |
| Video transcription and video deepfake screening | Further development and validation required |
| Deployment | Local development; production readiness not established |

## Limitations & Responsible AI

- Evidence retrieval currently relies on Wikipedia and is not comprehensive live-news verification.
- Claim extraction is sentence-based; relevant context can be missed, and only the first five claims are checked.
- Classifiers and NLI models may produce incorrect or conflicting results, even at high confidence.
- Political framing estimates are model-dependent and should not be treated as definitive judgments.
- Image deepfake screening is not forensic authentication and does not establish the authenticity of an entire video.
- Translation and speech services may require network access and may have language, length or rate limits.
- Local model inference and avatar rendering can be resource-intensive. No production-scale performance or accuracy benchmark is claimed.
- AI-generated summaries, audio and avatar videos should be independently checked before sharing.

## Roadmap

- [ ] Improve evidence context and conservative claim aggregation.
- [ ] Expand claim-level dashboard results and partial-coverage indicators.
- [ ] Evaluate models using diverse, labeled test datasets.
- [ ] Extend multilingual OCR and speech-language detection.
- [ ] Validate video transcription and develop video deepfake analysis.
- [ ] Publish reproducible Wav2Lip setup instructions and compatibility patches.
- [ ] Add persistent AI-generated media labels, resource management and production security improvements.

<img src="https://capsule-render.vercel.app/api?type=rect&color=7DD3FC&height=2" width="100%" alt="">

## Acknowledgements & Usage

NewsScope AI builds on open-source libraries, pretrained models and research from Hugging Face, PyTorch, OpenCV, Wikipedia and the Wav2Lip project. Third-party components and model weights remain subject to their respective licenses and usage restrictions. See the upstream repositories and included YuNet license for details. No blanket project license is asserted here.

## Developer

**Ananya Singh** — Information Science Engineering student

[![GitHub](https://img.shields.io/badge/GitHub-AnanyaSingh2305-181717?style=for-the-badge&logo=github)](https://github.com/AnanyaSingh2305)

<div align="center">

**Building AI tools for more informed, accessible and responsible news consumption.**

</div>
