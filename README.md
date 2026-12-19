# Intelligent Customer Support System

### Agentic AI | Machine Learning | Generative AI | Human-in-the-Loop | Adaptive Learning

## Project Overview

The Intelligent Customer Support System is a multi-agent AI application designed to automate customer support ticket classification, prioritisation, department routing, response generation, and human review.

The system combines traditional Machine Learning, Large Language Models (LLMs), knowledge retrieval, and human feedback to deliver an intelligent, risk-aware customer support workflow.

Developed as part of my MSc in Artificial Intelligence at the University of East London, United Kingdom.

## Key Features

- Automated customer support ticket classification
- Intelligent priority prediction and department routing
- Five-agent AI architecture
- Risk-aware decision-making and escalation
- Google Gemini-powered response generation
- Knowledge-based policy retrieval
- Human-in-the-loop review and approval
- Feedback-driven adaptive learning
- Separate customer and administrator portals
- Interactive dashboards and performance analytics
- Persistent ticket storage using SQLite

## System Architecture

The system consists of five specialised AI agents:

| Agent | Responsibility |
|---|---|
| Ticket Understanding Agent | Predicts ticket type, priority, and department using trained ML models. |
| Decision Agent | Determines ticket routing, assignment, and escalation actions. |
| Knowledge Agent | Retrieves relevant organisational policies and support information. |
| Response Agent | Generates context-aware customer responses using Google Gemini and fallback logic. |
| Feedback Agent | Retrieves relevant human-reviewed cases to support feedback-driven learning. |

SQLite provides persistent storage for tickets and human review records.

## Machine Learning Approach

The classification pipeline uses TF-IDF feature extraction and compares Logistic Regression with Linear Support Vector Machines (SVM).

Three independent classification tasks are implemented:

- Ticket Type Classification
- Priority Classification
- Department Classification

Linear SVM outperformed Logistic Regression across all three tasks in the recorded model comparison.

## Model Performance

Evaluation was conducted using 3,268 held-out test samples.

| Classification Task | Logistic Regression | Linear SVM |
|---|---:|---:|
| Ticket Type | 84.36% | **86.38%** |
| Priority | 59.24% | **63.00%** |
| Department | 49.88% | **60.31%** |

The Linear SVM model improved department classification accuracy by approximately 10.43 percentage points compared with the Logistic Regression baseline.

Additional evaluation reports, confusion matrices, and model comparison graphs are included in the project.

## Risk-Aware Decision-Making

The system applies priority-based decision policies:

- **High Priority:** Escalate for human review.
- **Medium Priority:** Assign to the appropriate department.
- **Low Priority:** Add to the relevant support queue.

This approach is designed to balance automation with human oversight, particularly for higher-priority customer support cases.

## Human-in-the-Loop and Adaptive Learning

Human reviewers can evaluate and correct AI-generated predictions, decisions, and responses.

The adaptive learning module incorporates reviewed tickets into candidate model retraining and compares candidate models against baseline models.

The current adaptive learning experiment uses a limited set of ten reviewed tickets. Further evaluation is required to establish reliable performance improvements.

## User Interfaces

### Customer Portal

- Customer support ticket submission
- Ticket status tracking
- Customer-facing responses
- User-friendly interface

### Administrator Dashboard

- Ticket management and monitoring
- Human review and approval
- AI agent output inspection
- Business performance analytics
- Adaptive learning monitoring

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Machine Learning | Scikit-learn, Linear SVM, Logistic Regression |
| Natural Language Processing | TF-IDF, Cosine Similarity |
| Generative AI | Google Gemini API |
| Frontend | Streamlit, CSS |
| Database | SQLite |
| Data Processing | Pandas, NumPy |
| Visualisation | Matplotlib |
| Version Control | Git, GitHub |

## Getting Started

Clone the repository:

```bash
git clone https://github.com/ImtiazNakib/Intelligent-Customer-Support-System.git
cd Intelligent-Customer-Support-System
```

Install the core dependencies:

```bash
pip install streamlit scikit-learn pandas numpy matplotlib joblib python-dotenv google-genai
```

Configure your own Gemini API key in a local `.env` file:

```env
GEMINI_API_KEY=your_api_key_here
```

Launch the customer portal:

```bash
streamlit run customer_portal.py
```

Never commit API keys or sensitive credentials to a public repository.

## Future Improvements

- Confidence-based risk assessment
- Advanced autonomous agent verification
- Improved priority and department classification
- Larger human feedback datasets
- Automated model monitoring
- Cloud deployment and scalability
- Production-grade security and authentication

## Research Interests

- Agentic AI
- Autonomous AI Systems
- Trustworthy and Responsible AI
- Human-in-the-Loop Machine Learning
- Adaptive Learning
- Applied Natural Language Processing
- Large Language Models

## Author

**Mohammad Imtiaz Nakib**

MSc Artificial Intelligence  
University of East London, United Kingdom

GitHub: https://github.com/ImtiazNakib

## Project Status

Academic research and development project exploring intelligent automation, multi-agent AI systems, and human-supervised decision-making.

Developed in 2026.
