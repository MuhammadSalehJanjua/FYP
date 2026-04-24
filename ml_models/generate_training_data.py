"""
Realistic Cryptojacking Training Dataset Generator

Generates dataset with real-world cryptojacking patterns based on:
- Known attack signatures (CPU/memory patterns)
- Time-series behavioral anomalies
- Process characteristics
- Network activity patterns
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os


class RealisticDatasetGenerator:
    def __init__(self, n_cryptojacking=1000, n_benign=1000, seed=42):
        """
        Generate realistic cryptojacking detection dataset
        
        Args:
            n_cryptojacking: Number of cryptojacking samples
            n_benign: Number of benign samples
            seed: Random seed for reproducibility
        """
        np.random.seed(seed)
        self.n_cryptojacking = n_cryptojacking
        self.n_benign = n_benign
        
    def generate_cryptojacking_sample(self):
        """
        Generate cryptojacking sample with realistic patterns:
        - High sustained CPU (70-99%)
        - Moderate to high memory (50-85%)
        - Periodic network bursts (mining pool communication)
        - Multiple CPU-intensive processes
        - Low variance (steady mining activity)
        """
        # Cryptojacking patterns from research
        cpu_percent = np.random.uniform(70, 99)
        memory_percent = np.random.uniform(50, 85)
        
        # Network: periodic bursts to mining pools
        network_bytes_sent = int(np.random.exponential(50000) + np.random.uniform(10000, 100000))
        network_bytes_recv = int(np.random.exponential(30000) + np.random.uniform(5000, 50000))
        
        # Process characteristics
        high_cpu_process_count = np.random.randint(2, 8)  # Multiple miners
        total_processes = np.random.randint(40, 100)
        
        # Low variance = steady mining
        cpu_variance = np.random.uniform(1, 8)
        memory_variance = np.random.uniform(1, 6)
        
        # Time-series features (simulated from running miner for 60s)
        cpu_trend = np.random.uniform(0.5, 2.0)  # Increasing trend
        memory_trend = np.random.uniform(0.3, 1.5)
        
        # Entropy of process names (cryptominers use random names)
        process_name_entropy = np.random.uniform(3.5, 5.0)
        
        # Network connections to suspicious IPs (mining pools)
        suspicious_connections = np.random.randint(1, 5)
        
        # GPU usage pattern (if cryptominer uses GPU)
        gpu_usage = np.random.choice([0, np.random.uniform(60, 100)], p=[0.3, 0.7])
        
        return {
            'cpu_percent': round(cpu_percent, 2),
            'memory_percent': round(memory_percent, 2),
            'network_bytes_sent': network_bytes_sent,
            'network_bytes_recv': network_bytes_recv,
            'high_cpu_process_count': high_cpu_process_count,
            'total_processes': total_processes,
            'cpu_variance': round(cpu_variance, 2),
            'memory_variance': round(memory_variance, 2),
            'cpu_trend': round(cpu_trend, 3),
            'memory_trend': round(memory_trend, 3),
            'process_name_entropy': round(process_name_entropy, 2),
            'suspicious_connections': suspicious_connections,
            'gpu_usage': round(gpu_usage, 2),
            'label': 'cryptojacking'
        }
    
    def generate_benign_sample(self):
        """
        Generate benign sample with normal system behavior:
        - Variable CPU (5-70%, with bursts)
        - Normal memory (20-60%)
        - Regular network patterns
        - Fewer high-CPU processes
        - Higher variance (normal usage spikes)
        """
        # Benign patterns: more variation
        cpu_type = np.random.choice(['idle', 'normal', 'burst'], p=[0.4, 0.4, 0.2])
        
        if cpu_type == 'idle':
            cpu_percent = np.random.uniform(5, 25)
        elif cpu_type == 'normal':
            cpu_percent = np.random.uniform(25, 55)
        else:  # burst (compilation, video processing, etc.)
            cpu_percent = np.random.uniform(55, 85)
        
        memory_percent = np.random.uniform(20, 65)
        
        # Normal network activity
        network_bytes_sent = int(np.random.exponential(20000) + np.random.uniform(1000, 30000))
        network_bytes_recv = int(np.random.exponential(40000) + np.random.uniform(5000, 80000))
        
        # Process characteristics
        high_cpu_process_count = np.random.randint(0, 4)  # Fewer high-CPU processes
        total_processes = np.random.randint(30, 120)
        
        # Higher variance = normal activity spikes
        cpu_variance = np.random.uniform(5, 25)
        memory_variance = np.random.uniform(3, 15)
        
        # Time-series features (normal fluctuation)
        cpu_trend = np.random.uniform(-1.0, 1.0)
        memory_trend = np.random.uniform(-0.5, 0.8)
        
        # Lower entropy (normal process names: chrome.exe, explorer.exe, etc.)
        process_name_entropy = np.random.uniform(2.0, 3.8)
        
        # Few or no suspicious connections
        suspicious_connections = np.random.randint(0, 2)
        
        # Low GPU usage (except gaming/graphics work)
        gpu_usage = np.random.choice([0, np.random.uniform(10, 40)], p=[0.8, 0.2])
        
        return {
            'cpu_percent': round(cpu_percent, 2),
            'memory_percent': round(memory_percent, 2),
            'network_bytes_sent': network_bytes_sent,
            'network_bytes_recv': network_bytes_recv,
            'high_cpu_process_count': high_cpu_process_count,
            'total_processes': total_processes,
            'cpu_variance': round(cpu_variance, 2),
            'memory_variance': round(memory_variance, 2),
            'cpu_trend': round(cpu_trend, 3),
            'memory_trend': round(memory_trend, 3),
            'process_name_entropy': round(process_name_entropy, 2),
            'suspicious_connections': suspicious_connections,
            'gpu_usage': round(gpu_usage, 2),
            'label': 'benign'
        }
    
    def generate_dataset(self, output_path='ml_models/datasets/realistic_training_data.csv'):
        """Generate complete dataset"""
        print(f"\n{'='*60}")
        print("Realistic Cryptojacking Dataset Generator")
        print(f"{'='*60}\n")
        
        print(f"Generating {self.n_cryptojacking} cryptojacking samples...")
        cryptojacking_samples = [self.generate_cryptojacking_sample() for _ in range(self.n_cryptojacking)]
        
        print(f"Generating {self.n_benign} benign samples...")
        benign_samples = [self.generate_benign_sample() for _ in range(self.n_benign)]
        
        # Combine and shuffle
        all_samples = cryptojacking_samples + benign_samples
        df = pd.DataFrame(all_samples)
        df = df.sample(frac=1, random_state=42).reset_index(drop=True)
        
        # Create directory if needed
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Save dataset
        df.to_csv(output_path, index=False)
        
        print(f"\n✓ Dataset saved to: {output_path}")
        print(f"✓ Total samples: {len(df)}")
        print(f"✓ Features: {len(df.columns) - 1}")
        print(f"✓ Class distribution:")
        print(df['label'].value_counts())
        
        # Show feature statistics
        print(f"\n{'='*60}")
        print("Feature Statistics (by class):")
        print(f"{'='*60}\n")
        
        for label in ['cryptojacking', 'benign']:
            print(f"\n{label.upper()} samples:")
            subset = df[df['label'] == label]
            print(f"  CPU:    {subset['cpu_percent'].mean():.1f}% ± {subset['cpu_percent'].std():.1f}%")
            print(f"  Memory: {subset['memory_percent'].mean():.1f}% ± {subset['memory_percent'].std():.1f}%")
            print(f"  High-CPU processes: {subset['high_cpu_process_count'].mean():.1f}")
            print(f"  CPU variance: {subset['cpu_variance'].mean():.1f}")
        
        print(f"\n{'='*60}")
        print("✓ Dataset generation complete!")
        print(f"{'='*60}\n")
        
        return df


if __name__ == "__main__":
    # Generate realistic dataset
    generator = RealisticDatasetGenerator(
        n_cryptojacking=1000,
        n_benign=1000,
        seed=42
    )
    
    df = generator.generate_dataset()
    
    print("\nSample rows:")
    print(df.head(10))
    print("\nDataset info:")
    print(df.info())
