"""
Master Training Script for Cryptojacking Detection Models

Orchestrates the complete training pipeline:
1. Generate realistic training dataset
2. Train XGBoost model
3. Train Random Forest model
4. Evaluate and compare models
5. Save best models
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ml_models.generate_training_data import RealisticDatasetGenerator
from ml_models.xgboost_model import XGBoostModel
from ml_models.random_forest_model import RandomForestModel


def main():
    print("\n" + "="*70)
    print(" CRYPTOJACKING DETECTION - ML MODEL TRAINING PIPELINE")
    print("="*70 + "\n")
    
    # Step 1: Generate dataset
    print("STEP 1: Generating Realistic Training Dataset")
    print("-" * 70)
    generator = RealisticDatasetGenerator(
        n_cryptojacking=1000,
        n_benign=1000,
        seed=42
    )
    dataset_path = 'ml_models/datasets/realistic_training_data.csv'
    df = generator.generate_dataset(dataset_path)
    
    # Step 2: Train XGBoost
    print("\n\nSTEP 2: Training XGBoost Model")
    print("-" * 70)
    xgb_model = XGBoostModel()
    X_train_xgb, X_test_xgb, y_train_xgb, y_test_xgb = xgb_model.prepare_data(
        dataset_path, test_size=0.3
    )
    xgb_model.train(X_train_xgb, y_train_xgb, hyperparameter_tuning=False)
    xgb_results = xgb_model.evaluate(X_test_xgb, y_test_xgb)
    xgb_model.save_model('ml_models/saved_models/xgboost.pkl')
    
    print(f"\n✓ XGBoost Results:")
    print(f"  Accuracy: {xgb_results['accuracy']:.4f}")
    print(f"  ROC-AUC:  {xgb_results['roc_auc']:.4f}")
    
    # Step 3: Train Random Forest
    print("\n\nSTEP 3: Training Random Forest Model")
    print("-" * 70)
    rf_model = RandomForestModel()
    X_train_rf, X_test_rf, y_train_rf, y_test_rf = rf_model.prepare_data(
        dataset_path, test_size=0.3
    )
    rf_model.train(X_train_rf, y_train_rf, hyperparameter_tuning=False)
    rf_results = rf_model.evaluate(X_test_rf, y_test_rf)
    rf_model.save_model('ml_models/saved_models/random_forest.pkl')
    
    print(f"\n✓ Random Forest Results:")
    print(f"  Accuracy: {rf_results['accuracy']:.4f}")
    print(f"  ROC-AUC:  {rf_results['roc_auc']:.4f}")
    
    # Step 4: Model Comparison
    print("\n\n" + "="*70)
    print(" MODEL COMPARISON")
    print("="*70)
    print(f"\n{'Model':<20} {'Accuracy':<15} {'ROC-AUC':<15}")
    print("-" * 70)
    print(f"{'XGBoost':<20} {xgb_results['accuracy']:<15.4f} {xgb_results['roc_auc']:<15.4f}")
    print(f"{'Random Forest':<20} {rf_results['accuracy']:<15.4f} {rf_results['roc_auc']:<15.4f}")
    
    # Determine best model
    best_model = "XGBoost" if xgb_results['roc_auc'] > rf_results['roc_auc'] else "Random Forest"
    print(f"\n✓ Best Model: {best_model}")
    
    # Step 5: Verification
    print("\n\n" + "="*70)
    print(" VERIFICATION")
    print("="*70)
    
    import joblib
    
    # Verify XGBoost model
    print("\n✓ Verifying XGBoost model file...")
    xgb_data = joblib.load('ml_models/saved_models/xgboost.pkl')
    print(f"  - Model type: {type(xgb_data['model'])}")
    print(f"  - Features: {len(xgb_data['feature_names'])}")
    print(f"  - Feature names: {xgb_data['feature_names'][:5]}...")
    
    # Verify Random Forest model
    print("\n✓ Verifying Random Forest model file...")
    rf_data = joblib.load('ml_models/saved_models/random_forest.pkl')
    print(f"  - Model type: {type(rf_data['model'])}")
    print(f"  - Features: {len(rf_data['feature_names'])}")
    print(f"  - Feature names: {rf_data['feature_names'][:5]}...")
    
    print("\n\n" + "="*70)
    print(" ✓ TRAINING PIPELINE COMPLETED SUCCESSFULLY!")
    print("="*70)
    print(f"\nSaved models:")
    print(f"  - ml_models/saved_models/xgboost.pkl")
    print(f"  - ml_models/saved_models/random_forest.pkl")
    print(f"\nEvaluation reports:")
    print(f"  - ml_models/evaluation/")
    print(f"\nDataset:") 
    print(f"  - {dataset_path}")
    print("\n")


if __name__ == "__main__":
    main()
