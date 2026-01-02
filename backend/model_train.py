import pandas as pd
import numpy as np
from backend.preprocess import preprocess_data
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv1D, MaxPooling1D, Flatten, Dense

def train_model():
    # Load and preprocess the data
    df = pd.read_csv('data/upi_transactions.csv')
    scaled_features, labels = preprocess_data(df)
    
    # Reshape data for CNN model (samples, timesteps, features)
    X = np.reshape(scaled_features, (scaled_features.shape[0], scaled_features.shape[1], 1))
    y = labels.values
    
    # Build the CNN model
    model = Sequential([
        Conv1D(filters=32, kernel_size=2, activation='relu', input_shape=(X.shape[1], 1)),
        MaxPooling1D(pool_size=1),
        Flatten(),
        Dense(50, activation='relu'),
        Dense(1, activation='sigmoid')
    ])
    
    # Compile the model
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    
    # Train the model
    model.fit(X, y, epochs=10, batch_size=32, validation_split=0.2)
    
    # Save the model
    model.save('models/cnn_model.h5')

if __name__ == '__main__':
    train_model()
    print("Model trained and saved.")
