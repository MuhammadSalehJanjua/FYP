"""
Random Forest Model for Cryptojacking Detection
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import os
from datetime import datetime


class RandomForestModel:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = None
        self.best_params = None
        
    def prepare_data(self, data_path: str, test_size: float = 0.3):
        """
        Load and prepare data for training
        
        Args:
            data_path: Path to CSV file with features
            test_size: Proportion of data for testing
            
        Returns:
            X_train, X_test, y_train, y_test
        """
        print(f"\n=== Loading Data from {data_path} ===")
        df = pd.read_csv(data_path)
        
        # Separate features and labels
        X = df.drop(['label', 'file_path', 'sha256'], axis=1, errors='ignore')
        y = df['label'].map({'cryptojacking': 1, 'benign': 0})
        
        # Store feature names
        self.feature_names = X.columns.tolist()
        
        # Handle missing values
        X = X.fillna(0)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        print(f"✓ Training samples: {len(X_train)}")
        print(f"✓ Test samples: {len(X_test)}")
        print(f"✓ Features: {len(self.feature_names)}")
        print(f"✓ Class distribution (train): {dict(y_train.value_counts())}")
        
        return X_train_scaled, X_test_scaled, y_train, y_test
    
    def train(self, X_train, y_train, hyperparameter_tuning: bool = True):
        """
        Train Random Forest model
        
        Args:
            X_train: Training features
            y_train: Training labels
            hyperparameter_tuning: Whether to perform grid search
        """
        print("\n=== Training Random Forest Model ===")
        
        if hyperparameter_tuning:
            print("Performing hyperparameter tuning...")
            param_grid = {
                'n_estimators': [100, 200, 300],
                'max_depth': [10, 20, 30, None],
                'min_samples_split': [2, 5, 10],
                'min_samples_leaf': [1, 2, 4],
                'max_features': ['sqrt', 'log2']
            }
            
            rf = RandomForestClassifier(random_state=42)
            grid_search = GridSearchCV(
                rf, param_grid, cv=5, scoring='f1', n_jobs=-1, verbose=1
            )
            grid_search.fit(X_train, y_train)
            
            self.model = grid_search.best_estimator_
            self.best_params = grid_search.best_params_
            print(f"✓ Best parameters: {self.best_params}")
        else:
            # Use default good parameters
            self.model = RandomForestClassifier(
                n_estimators=200,
                max_depth=20,
                min_samples_split=5,
                min_samples_leaf=2,
                max_features='sqrt',
                random_state=42,
                n_jobs=-1
            )
            self.model.fit(X_train, y_train)
        
        # Cross-validation
        cv_scores = cross_val_score(self.model, X_train, y_train, cv=5, scoring='f1')
        print(f"✓ Cross-validation F1 scores: {cv_scores}")
        print(f"✓ Mean CV F1: {cv_scores.mean():.4f} (+/- {cv_scores.std()*2:.4f})")
    
    def evaluate(self, X_test, y_test, output_dir: str = 'ml_models/evaluation'):
        """
        Evaluate model performance
        
        Args:
            X_test: Test features
            y_test: Test labels
            output_dir: Directory to save evaluation results
        """
        print("\n=== Evaluating Model ===")
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Predictions
        y_pred = self.model.predict(X_test)
        y_pred_proba = self.model.predict_proba(X_test)[:, 1]
        
        # Classification report
        print("\nClassification Report:")
        report = classification_report(y_test, y_pred, target_names=['Benign', 'Cryptojacking'])
        print(report)
        
        # Save report
        with open(os.path.join(output_dir, 'classification_report_rf.txt'), 'w') as f:
            f.write(report)
        
        # Confusion Matrix
        cm = confusion_matrix(y_test, y_pred)
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                    xticklabels=['Benign', 'Cryptojacking'],
                    yticklabels=['Benign', 'Cryptojacking'])
        plt.title('Confusion Matrix - Random Forest')
        plt.ylabel('True Label')
        plt.xlabel('Predicted Label')
        plt.savefig(os.path.join(output_dir, 'confusion_matrix_rf.png'))
        plt.close()
        print(f"✓ Confusion matrix saved")
        
        # ROC Curve
        fpr, tpr, thresholds = roc_curve(y_test, y_pred_proba)
        roc_auc = roc_auc_score(y_test, y_pred_proba)
        
        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, color='darkorange', lw=2, label=f'ROC curve (AUC = {roc_auc:.4f})')
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title('ROC Curve - Random Forest')
        plt.legend(loc="lower right")
        plt.savefig(os.path.join(output_dir, 'roc_curve_rf.png'))
        plt.close()
        print(f"✓ ROC curve saved (AUC: {roc_auc:.4f})")
        
        # Feature Importance
        self.plot_feature_importance(output_dir)
        
        return {
            'accuracy': self.model.score(X_test, y_test),
            'roc_auc': roc_auc
        }
    
    def plot_feature_importance(self, output_dir: str):
        """Plot feature importance"""
        if self.feature_names is None:
            return
        
        importances = self.model.feature_importances_
        indices = np.argsort(importances)[::-1][:20]  # Top 20 features
        
        plt.figure(figsize=(10, 8))
        plt.title('Top 20 Feature Importances - Random Forest')
        plt.barh(range(len(indices)), importances[indices])
        plt.yticks(range(len(indices)), [self.feature_names[i] for i in indices])
        plt.xlabel('Importance')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'feature_importance_rf.png'))
        plt.close()
        print(f"✓ Feature importance plot saved")
    
    def save_model(self, model_path: str = 'ml_models/saved_models/random_forest.pkl'):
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
        self.best_params = data.get('best_params')
        print(f"✓ Model loaded from {model_path}")
    
    def predict(self, X):
        """Make predictions on new data"""
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)
        return predictions, probabilities


if __name__ == "__main__":
    # Train Random Forest model
    rf_model = RandomForestModel()
    
    # Prepare data
    X_train, X_test, y_train, y_test = rf_model.prepare_data(
        'ml_models/datasets/realistic_training_data.csv'
    )
    
    # Train model
    rf_model.train(X_train, y_train, hyperparameter_tuning=False)
    
    # Evaluate
    results = rf_model.evaluate(X_test, y_test)
    print(f"\n✓ Final Accuracy: {results['accuracy']:.4f}")
    print(f"✓ Final ROC-AUC: {results['roc_auc']:.4f}")
    
    # Save model
    rf_model.save_model()
