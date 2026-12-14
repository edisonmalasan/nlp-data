"""Tested loading example for the v2 training view."""
import pandas as pd

train = pd.read_csv("train_balanced.csv")
dev = pd.read_csv("dev.csv")
test = pd.read_csv("test.csv")
for name, df in (("train", train), ("dev", dev), ("test", test)):
    assert df["comment_id"].is_unique, name
    assert set(df["label"]) <= {0, 1}, name
print("train", len(train), "dev", len(dev), "test", len(test))
print("actionable share  train", round(train.label.mean(), 3),
      "dev", round(dev.label.mean(), 3), "test", round(test.label.mean(), 3))
