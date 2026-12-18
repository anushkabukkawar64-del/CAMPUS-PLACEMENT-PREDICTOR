# Campus Placement Predictor

**Predict Potential. Empower Careers.**

An academic Machine Learning web application that predicts final-year student placement outcomes using `CGPA`, `internships_count`, `projects_count`, `coding_skill_score`, and `communication_skill_score` to help university placement cells identify students who may need additional training.

## Project Structure

- `dataset/student_placement_prediction_dataset_2026.csv` — 100,000-row, 26-column dataset used for cleaning, EDA, model comparison, and prediction.
- `backend/train_model.py` — Audits/cleans the dataset, trains and evaluates **Logistic Regression**, **Decision Tree**, **KNN**, and **Random Forest** (with 80/20 stratified split, repeated 5×2 cross-validation, ROC curves, confusion matrices, timings, and a weighted Decision Matrix), saves the winning pipeline to `models/placement_model.joblib`, writes `models/evaluation_results.json`, and generates 5 PNG plots in `eda_plots/`.
- `backend/model_service.py` — Input validation, model inference, feature-level explanation, and tailored student recommendations.
- `backend/server.py` — Multi-threaded Python HTTP server serving the REST API (`/api/health`, `/api/results`, `/api/predict`, `/api/analytics`, `/api/reload-model`) and static frontend.
- `frontend/` — Modular HTML5, CSS3, and ES6-module frontend implementing all five dashboard views:
  1. Overview
  2. Predict Placement
  3. Model Insights
  4. Dataset & Analytics
  5. About Project

## Quick Start

1. **Train & evaluate all 4 models (generates `models/placement_model.joblib`, `models/evaluation_results.json`, and `eda_plots/*.png`):**
   ```bash
   python3 backend/train_model.py
   ```

2. **Run the web server:**
   ```bash
   python3 backend/server.py
   ```
   Then open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.
