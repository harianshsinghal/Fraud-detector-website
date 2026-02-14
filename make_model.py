import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression

X = np.array([
    [20000, 5000],
    [40000, 10000],
    [30000, 15000],
    [50000, 30000],
    [60000, 25000],
    [25000, 20000],
    [70000, 50000],
    [80000, 60000],
    [90000, 10000],
    [100000, 20000],
])
y = np.array([0, 0, 1, 1, 0, 1, 0, 0, 0, 0])

model = LogisticRegression()
model.fit(X, y)

joblib.dump(model, "model.pkl")
print("✅ model.pkl created successfully for sklearn 1.7.2!")
