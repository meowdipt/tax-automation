# Tax Reporting Automation

This project automates tax reporting for Russian tax system.

## Features

- Calculate taxes: VAT, Profit, Personal Income Tax
- Generate reports: Balance Sheet, Profit and Loss Statement
- Sign reports with digital signature
- Background task processing with Celery
- REST API with FastAPI

## Requirements

- Python 3.11+
- Redis (for Celery)

## Installation

```bash
git clone https://github.com/<your-username>/tax-automation.git
cd tax-automation
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# или .venv\Scripts\activate для Windows
pip install -r requirements.txt