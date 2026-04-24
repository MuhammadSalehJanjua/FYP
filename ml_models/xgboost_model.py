"""
XGBoost Model for Cryptojacking Detection
"""
import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import os
from datetime import datetime


class XGBoostModel:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = None
        self.best_params = None
        
    def prepare_data(self, data_path: str, test_size: float = 0.3):
        """Load and prepare data for training"""
        print(f"\n=== Loading Data from {data_path} ===")
        df = pd.read_csv(data_path)
        
        X = df.drop(['label', 'file_path', 'sha256'], axis=1, errors='ignore')
        y = df['label'].map({'cryptojacking': 1, 'benign': 0})
        
        self.feature_names = X.columns.tolist()
        X = X.fillna(0)
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        print(f"✓ Training samples: {len(X_train)}")
        print(f"✓ Test samples: {len(X_test)}")
        
        return X_train_scaled, X_test_scaled, y_train, y_test
    
    def train(self, X_train, y_train, hyperparameter_tuning: bool = True):
        """Train XGBoost model"""
        print("\n=== Training XGBoost Model ===")
        
        # Calculate scale_pos_weight for imbalanced data
        scale_pos_weight = (y_train == 0).sum() / (y_train == 1).sum()
        
        if hyperparameter_tuning:
            print("Performing hyperparameter tuning...")
            param_grid = {
                'n_estimators': [100, 200, 300],
                'max_depth': [3, 5, 7],
                'learning_rate': [0.01, 0.1, 0.3],
                'subsample': [0.8, 1.0],
                'colsample_bytree': [0.8, 1.0]
            }
            
            xgb_model = xgb.XGBClassifier(
                scale_pos_weight=scale_pos_weight,
                random_state=42,
                use_label_encoder=False,
                eval_metric='logloss'
            )
            
            grid_search = GridSearchCV(
                xgb_model, param_grid, cv=5, scoring='f1', n_jobs=-1, verbose=1
            )
            grid_search.fit(X_train, y_train)
            
            self.model = grid_search.best_estimator_
            self.best_params = grid_search.best_params_
            print(f"✓ Best parameters: {self.best_params}")
        else:
            # Use good default parameters
            self.model = xgb.XGBClassifier(
                n_estimators=200,
                max_depth=5,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                scale_pos_weight=scale_pos_weight,
                random_state=42,
                use_label_encoder=False,
                eval_metric='logloss'
            )
            self.model.fit(X_train, y_train)
        
        print("✓ Training completed")
    
    def evaluate(self, X_test, y_test, output_dir: str = 'ml_models/evaluation'):
        """Evaluate model performance"""
        print("\n=== Evaluating Model ===")
        os.makedirs(output_dir, exist_ok=True)
        
        y_pred = self.model.predict(X_test)
        y_pred_proba = self.model.predict_proba(X_test)[:, 1]
        
        # Classification report
        print("\nClassification Report:")
        report = classification_report(y_test, y_pred, target_names=['Benign', 'Cryptojacking'])
        print(report)
        
        with open(os.path.join(output_dir, 'classification_report_xgb.txt'), 'w') as f:
            f.write(report)
        
        # Confusion Matrix
        cm = confusion_matrix(y_test, y_pred)
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Greens',
                    xticklabels=['Benign', 'Cryptojacking'],
                    yticklabels=['Benign', 'Cryptojacking'])
        plt.title('Confusion Matrix - XGBoost')
        plt.ylabel('True Label')
        plt.xlabel('Predicted Label')
        plt.savefig(os.path.join(output_dir, 'confusion_matrix_xgb.png'))
        plt.close()
        
        # ROC Curve
        fpr, tpr, _ = roc_curve(y_test, y_pred_proba)
        roc_auc = roc_auc_score(y_test, y_pred_proba)
        
        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, color='green', lw=2, label=f'ROC curve (AUC = {roc_auc:.4f})')
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title('ROC Curve - XGBoost')
        plt.legend(loc="lower right")
        plt.savefig(os.path.join(output_dir, 'roc_curve_xgb.png'))
        plt.close()
        print(f"✓ ROC-AUC: {roc_auc:.4f}")
        
        # Feature Importance
        self.plot_feature_importance(output_dir)
        
        return {
            'accuracy': self.model.score(X_test, y_test),
            'roc_auc': roc_auc
        }
    
    def plot_feature_importance(self, output_dir: str):
        """Plot feature importance"""
        importances = self.model.feature_importances_
        indices = np.argsort(importances)[::-1][:20]
        
        plt.figure(figsize=(10, 8))
        plt.title('Top 20 Feature Importances - XGBoost')
        plt.barh(range(len(indices)), importances[indices], color='green', alpha=0.7)
        plt.yticks(range(len(indices)), [self.feature_names[i] for i in indices])
        plt.xlabel('Importance')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'feature_importance_xgb.png'))
        plt.close()
    
    def save_model(self, model_path: str = 'ml_models/saved_models/xgboost.pkl'):
        """Save trained model"""
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'best_params': self.best_params,
            'timestamp': datetime.now().isoformat()
        }, model_path)
        print(f"✓ Model saved to {model_path}")
    
    def load_model(self, model_path: str):
        """Load trained model"""
        data = joblib.load(model_path)
        self.model = data['model']
        self.scaler = data['scaler']
        self.feature_names = data['feature_names']
        print(f"✓ Model loaded from {model_path}")
    
    def predict(self, X):
        """Make predictions"""
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)
        return predictions, probabilities


if __name__ == "__main__":
    xgb_model = XGBoostModel()
    
    X_train, X_test, y_train, y_test = xgb_model.prepare_data(
        'ml_models/datasets/realistic_training_data.csv'
    )
    
    xgb_model.train(X_train, y_train, hyperparameter_tuning=False)
    results = xgb_model.evaluate(X_test, y_test)
    
    print(f"\n✓ Final Accuracy: {results['accuracy']:.4f}")
    print(f"✓ Final ROC-AUC: {results['roc_auc']:.4f}")
    
    xgb_model.save_model()

