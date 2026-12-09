# SentinelAI 2.0

### AI-Powered Threat Detection & Security Analytics Platform

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite)
![Ollama](https://img.shields.io/badge/Ollama-000000?style=for-the-badge&logo=ollama)
![Machine Learning](https://img.shields.io/badge/Machine_Learning-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)

## Project Overview

SentinelAI 2.0 is an AI-powered Security Operations Center (SOC)
platform that integrates machine learning, security analytics,
interactive threat visualization and generative AI-assisted
incident reporting.

The platform demonstrates an end-to-end security operations
workflow, from network traffic classification and automated
alert generation to incident investigation, reporting and
resolution.

This project was developed to explore the practical integration
of cybersecurity, artificial intelligence, full-stack development
and security engineering.

## Command Center

![SentinelAI Command Center](screenshots/command-center.png)

## Project Highlights

| Capability | Implementation |
|---|---|
| Threat Detection | Random Forest Classifier |
| Anomaly Detection Research | Isolation Forest |
| Explainable AI | SHAP |
| Model Input Features | 194 |
| Generative AI | Qwen3:4b |
| Local LLM Inference | Ollama |
| SOC Workspaces | 8 |
| Automated Regression Checks | 37/37 Passed |
| Architecture | Local multi-service application |

## Key Features

### Machine Learning-Based Threat Detection

- Supervised network traffic classification using Random Forest.
- Classification of normal and potentially malicious activity.
- Single-record and batch-based threat analysis.
- Probability-based classification and configurable model threshold.
- Model evaluation and false-positive investigation.

### Anomaly Detection and Explainable AI

- Unsupervised anomaly detection using Isolation Forest.
- Global and local model explainability using SHAP.
- Analysis of false positives and false negatives.
- Security-focused interpretation of model predictions.

These capabilities were developed as supporting machine learning
experiments. The integrated SOC platform uses Random Forest
for its operational classification workflow.

### Security Operations Dashboard

- Interactive SOC command center.
- Cinematic and digital-radar 3D globe visualization.
- Security metrics and historical threat analytics.
- Threat classification and severity visualization.
- Prediction history and investigation workspaces.
- Infrastructure and application health monitoring.

### Incident and Alert Management

- Automatic alert generation for attack classifications.
- Probability-based alert severity assignment.
- Critical, High, Medium and Low severity levels.
- Alert acknowledgement and resolution workflows.
- Persistent incident and prediction records.
- Evidence-based investigation and report exports.

### Generative AI Incident Reporting

- Local Qwen3:4b model integration through Ollama.
- Structured incident report generation.
- Evidence extraction from stored security records.
- Investigation and remediation recommendations.
- Separation of authoritative evidence from AI interpretation.
- Structured output validation.
- Mandatory analyst review before operational action.

### Application Security

- API key-based service authentication.
- PBKDF2-SHA256 password hashing.
- Secure session token generation.
- HTTP-only and SameSite session cookies.
- Session expiration and login rate limiting.
- Request origin validation.
- Request size restrictions.
- Strict input feature validation.
- Parameterized database queries.
- Atomic prediction and alert persistence.
- Localhost-restricted service communication.

## System Architecture

![SentinelAI Architecture](architecture/architecture.png)

### Architecture Components

| Component | Responsibility |
|---|---|
| React Frontend | Interactive SOC interface |
| FastAPI Gateway | Authentication and application APIs |
| Detection API | Machine learning inference |
| Random Forest | Network traffic classification |
| SQLite | Prediction and incident persistence |
| Reporting Engine | Evidence extraction and report validation |
| Ollama | Local language model inference |
| Qwen3:4b | AI-assisted incident report generation |

## End-to-End Working Flow

1. Analyst authenticates to the SentinelAI dashboard.
2. Network feature records are uploaded for analysis.
3. The backend validates the submitted data.
4. The detection API performs machine learning inference.
5. Classification results are stored in SQLite.
6. Potential threats generate corresponding security alerts.
7. Analysts investigate and acknowledge alerts.
8. The reporting engine extracts relevant incident evidence.
9. Qwen generates a structured incident report.
10. The application validates and presents the draft report.
11. The analyst reviews the findings and resolves the alert.

## Application Workspaces

### 01. Command Center

Centralized security metrics, threat visualization,
recent alerts and service availability.

![Command Center](screenshots/command-center.png)

### 02. Threat Analysis

Individual network traffic classification with probability
and severity indicators.

![Threat Analysis](screenshots/threat-analysis.png)

### 03. Batch Analysis

Multiple network record classification and aggregated
security results.

![Batch Analysis](screenshots/batch-analysis.png)

### 04. Threat History

Historical prediction records with filtering and search.

![Threat History](screenshots/threat-history.png)

### 05. Threat Intelligence

Security analytics, classification trends, probability
distribution and severity statistics.

![Threat Intelligence](screenshots/threat-intelligence.png)

### 06. Alert Management

Security alert investigation, acknowledgement and resolution.

![Alert Management](screenshots/alert-management.png)

### 07. AI Incident Reporting

Locally generated incident reports with supporting evidence,
investigation recommendations and analyst review requirements.

![AI Incident Reporting](screenshots/incident-reporting.png)

### 08. System Health

Availability monitoring of the backend, detection API,
machine learning model, database and AI reporting services.

![System Health](screenshots/system-health.png)

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Uvicorn |
| Machine Learning | Scikit-learn, Pandas, NumPy |
| Classification | Random Forest |
| Anomaly Detection | Isolation Forest |
| Explainable AI | SHAP |
| Generative AI | Ollama, Qwen3:4b |
| Visualization | Three.js, React Globe GL, ECharts |
| Database | SQLite |
| Prototyping | Streamlit |
| Automation | PowerShell |
| Version Control | Git, GitHub |

## Repository Structure

```text
SentinelAI/
|-- Module-7/       # Machine learning threat detection
|-- Module-8/       # Unsupervised anomaly detection
|-- Module-9/       # Explainable AI
|-- Module-10/      # Detection REST API
|-- Module-11/      # Streamlit dashboard and database services
|-- Module-12/      # Generative AI reporting engine
|-- Module-13/      # Integrated SentinelAI 2.0 platform
|   |-- backend/
|   |-- frontend/
|   |-- tests/
|   |-- docs/
|   |-- start_sentinelai.ps1
|   |-- stop_sentinelai.ps1
|-- architecture/
|-- screenshots/
|-- .gitignore
|-- README.md
```

## Testing and Validation

The integrated application successfully passed 37 automated
regression checks during local development.

The validation covered:

- Authentication and unauthorized access prevention.
- Invalid request origin rejection.
- Oversized request handling.
- Machine learning input validation.
- Single and batch threat classification.
- Automatic security alert generation.
- Database persistence.
- Historical analytics consistency.
- Alert lifecycle enforcement.
- Local AI incident report generation.
- Incident evidence consistency.
- Analyst review enforcement.
- Session termination.

These checks validate the tested application workflows.
They do not constitute a comprehensive penetration test
or demonstrate production readiness.

## Project Scope and Limitations

This repository is a technical portfolio showcasing the
architecture, source code and capabilities of SentinelAI.

- The application was developed and tested in a local environment.
- The geographical threat globe is a simulated visualization,
  not a live global threat intelligence feed.
- Model predictions represent potential threats, not confirmed
  security breaches.
- AI-generated reports require independent analyst verification.
- Automated remediation is intentionally not implemented.
- Training datasets, trained model binaries, credentials,
  databases and installed dependencies are excluded.
- Additional local configuration and model artifacts are
  required to execute the application.

## Future Enhancements

- Real-time network telemetry ingestion.
- SIEM and EDR integrations.
- Cloud security monitoring integrations.
- Role-based access control.
- Advanced security event correlation.
- Threat intelligence enrichment.
- Containerized deployment.
- CI/CD and automated security scanning.

## Author

**Tejas Kothawale**

Cloud & Infrastructure Security and Operations Engineer

Areas of Interest:
Cloud Security | Cybersecurity | Security Engineering |
Artificial Intelligence | DevSecOps | Security Automation

## Disclaimer

SentinelAI is an educational and research-oriented security
engineering project developed using authorized lab data.

It is intended for learning, technical demonstration and
portfolio purposes.
